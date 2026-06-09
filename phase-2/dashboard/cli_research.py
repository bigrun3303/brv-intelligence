"""BRV CLI Research — 终端版 Dashboard，无需浏览器。

用法:
  python cli_research.py bonn-group.com
  python cli_research.py emsteel.com --name "EMSTEEL"
"""
import sys
from pathlib import Path

BRV_BASE = Path(__file__).resolve().parents[1].parent
sys.path.insert(0, str(BRV_BASE / "phase-2/website-crawler/src"))

from crawler import fetch_page
from parser import extract_emails, extract_phones, extract_socials, extract_meta

import sqlite3
import os
import uuid
import argparse
import shlex
import subprocess
from datetime import datetime, timezone

DB = BRV_BASE / "data_base" / "brv.db"


def get_db_path() -> Path:
    override = os.environ.get("BRV_DB_PATH")
    if override:
        return Path(override)
    return DB


def record_case_event(domain: str, tool_name: str, evidence_type: str, snippet: str = "") -> str:
    conn = sqlite3.connect(str(get_db_path()))
    conn.execute("PRAGMA foreign_keys = ON")
    now = datetime.now(timezone.utc).isoformat()
    case_id = f"case_{uuid.uuid4().hex[:12]}"
    conn.execute(
        """INSERT INTO brv_cases
        (case_id, domain, status, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?)""",
        (case_id, domain, "open", now, now),
    )
    conn.execute(
        """INSERT INTO brv_blackboard_evidence
        (case_id, tool_name, evidence_type, snippet, polarity, captured_at)
        VALUES (?, ?, ?, ?, ?, ?)""",
        (case_id, tool_name, evidence_type, snippet, "neutral", now),
    )
    conn.commit()
    conn.close()
    return case_id

def persist_results(domain: str, url: str, emails: list, phones: list, meta: dict) -> str:
    conn = sqlite3.connect(str(get_db_path()))
    conn.execute("PRAGMA foreign_keys = ON")
    now = datetime.now(timezone.utc).isoformat()
    existing = conn.execute("SELECT id FROM brv_companies WHERE domain=?", (domain,)).fetchone()
    if existing:
        cid = existing[0]
        conn.execute("UPDATE brv_companies SET name=?,website=?,description=?,last_updated=? WHERE id=?",
            (meta.get("title", ""), url, meta.get("description", ""), now, cid))
        action = "updated"
    else:
        cur = conn.execute(
            "INSERT INTO brv_companies(domain,name,website,description,first_seen,last_updated) VALUES(?,?,?,?,?,?)",
            (domain, meta.get("title", ""), url, meta.get("description", ""), now, now))
        cid = cur.lastrowid
        action = "created"
    for ct, items in [("email", emails), ("phone", phones)]:
        for item in items:
            val = item if isinstance(item, str) else item.get("value", "")
            if val and not conn.execute(
                "SELECT id FROM brv_contacts WHERE company_id=? AND type=? AND value=?", (cid, ct, val)
            ).fetchone():
                conn.execute(
                    "INSERT INTO brv_contacts(company_id,type,value,source,created_at) VALUES(?,?,?,?,?)",
                    (cid, ct, val, "website_crawler", now))
    conn.commit()
    conn.close()
    return action

# ══════════════════ Multi-tool Pipeline ══════════════════

def parse_args():
    parser = argparse.ArgumentParser(description="BRV Research CLI")
    parser.add_argument("domain", help="Target domain")
    parser.add_argument("--stage", choices=["crawler","harvester","mx_check","email_pattern","all"],
                        default="all", help="Which stage to run")
    return parser.parse_args()


def _parse_harvester_output(stdout: str) -> dict:
    """从 theHarvester 文本输出提取 Hosts, IPs, URLs。"""
    hosts, ips, urls = [], [], []
    current_section = None
    for line in stdout.splitlines():
        line = line.strip()
        if line.startswith("[*] Hosts found:"):
            current_section = "hosts"; continue
        if line.startswith("[*] IPs found:"):
            current_section = "ips"; continue
        if line.startswith("[*] URLs found:"):
            current_section = "urls"; continue
        if line.startswith("[*]") or not line:
            current_section = None; continue
        if current_section == "hosts":
            hosts.append(line)
        elif current_section == "ips":
            ips.append(line.split(":")[0] if ":" in line else line)
        elif current_section == "urls":
            urls.append(line)
    return {"hosts": hosts, "ips": ips, "urls": urls}


def run_harvester(domain: str) -> dict:
    """Run theHarvester via uv subprocess wrapper or direct CLI."""
    harvester_cmd = os.environ.get("BRV_HARVESTER_CMD", "theHarvester")
    harvester_dir = os.environ.get(
        "BRV_HARVESTER_DIR",
        str(BRV_BASE / "phase-2/external-tools/theharvester")
    )
    cmd = [harvester_cmd, "-d", domain,
           "-b", "crtsh,dnsdumpster,hackertarget,rapiddns,subdomaincenter,urlscan,certspotter",
           "-l", "200", "-q"]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=120,
                            cwd=harvester_dir)
    parsed = _parse_harvester_output(result.stdout)
    return {
        "tool": "theHarvester", "exit_code": result.returncode,
        "stdout": result.stdout[-5000:], "stderr": result.stderr[-1000:],
        "hosts": parsed["hosts"], "ips": parsed["ips"],
    }


def run_mx_check(domain: str) -> dict:
    """Run MX check via mx-check venv subprocess."""
    mx_venv = os.environ.get(
        "BRV_MX_PYTHON",
        str(BRV_BASE / "phase-2/mx-check/.venv/bin/python")
    )
    safe_domain = shlex.quote(domain)
    code = f"from mx_check import mx_check; print(mx_check({safe_domain}))"
    env = os.environ.copy()
    env["PYTHONPATH"] = os.environ.get(
        "BRV_MX_SRC",
        str(BRV_BASE / "phase-2/mx-check/src")
    )
    result = subprocess.run([mx_venv, "-c", code], capture_output=True, text=True, timeout=30, env=env)
    return {"tool": "mx_check", "exit_code": result.returncode, "output": result.stdout.strip()}


def run_email_pattern(domain: str, emails: list[str]) -> dict:
    """Learn email pattern via mx-check venv subprocess."""
    mx_venv = os.environ.get(
        "BRV_MX_PYTHON",
        str(BRV_BASE / "phase-2/mx-check/.venv/bin/python")
    )
    safe_domain = shlex.quote(domain)
    quoted_emails = ", ".join(shlex.quote(e) for e in emails)
    code = (
        f"from email_pattern import learn_pattern; "
        f"print(learn_pattern({safe_domain}, [{quoted_emails}]))"
    )
    env = os.environ.copy()
    env["PYTHONPATH"] = os.environ.get(
        "BRV_EMAIL_PATTERN_SRC",
        str(BRV_BASE / "phase-2/email-pattern/src")
    )
    result = subprocess.run([mx_venv, "-c", code], capture_output=True, text=True, timeout=30, env=env)
    return {"tool": "email_pattern", "exit_code": result.returncode, "output": result.stdout.strip()}


def _get_known_emails(domain: str) -> list[str]:
    """从已知数据源获取目标域名的邮箱列表。"""
    emails = []
    try:
        conn = sqlite3.connect(str(get_db_path()))
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            "SELECT c.value FROM brv_contacts c "
            "JOIN brv_companies p ON p.id = c.company_id "
            "WHERE p.domain = ? AND c.type = 'email'",
            (domain,)
        ).fetchall()
        emails = [r["value"] for r in rows]
        conn.close()
    except Exception:
        pass
    return emails


def research(domain: str):
    url = "https://" + domain if "://" not in domain else domain
    domain_name = domain.replace("https://", "").replace("http://", "").rstrip("/")

    print(f"🔍 正在研究 {domain_name} ...")
    try:
        page = fetch_page(url)
        html = page.get("html", "")
        emails = extract_emails(html)
        phones = extract_phones(html)
        socials = extract_socials(html)
        meta = extract_meta(html)

        print(f"✅ Crawler 完成: 邮箱 {len(emails)}, 电话 {len(phones)}, 社媒 {len(socials)}")
        print()

        # --- Company ---
        title = meta.get("title", domain_name)
        desc = meta.get("description", "")
        print(f"🏢 {title}")
        print(f"   {domain_name}")
        if desc:
            print(f"   {desc[:120]}")
        print()

        # --- Emails ---
        if emails:
            print("📧 邮箱:")
            for e in emails:
                val = e if isinstance(e, str) else e.get("value", "")
                print(f"   - {val}")
            print()

        # --- Phones ---
        if phones:
            print("📞 电话:")
            for p in phones:
                val = p if isinstance(p, str) else p.get("value", "")
                print(f"   - {val}")
            print()

        # --- Social ---
        if socials:
            print("🔗 社媒:")
            for s in socials:
                if isinstance(s, dict):
                    print(f"   - {s.get('platform', '?')}: {s.get('url', '?')}")
                else:
                    print(f"   - {s}")
            print()

        # --- Persist ---
        action = persist_results(domain_name, url, emails, phones, meta)
        print(f"💾 已{action}到数据库")

        # --- DB Stats ---
        conn = sqlite3.connect(str(get_db_path()))
        c = conn.execute("SELECT COUNT(*) FROM brv_companies").fetchone()[0]
        t = conn.execute("SELECT COUNT(*) FROM brv_contacts").fetchone()[0]
        conn.close()
        print(f"📊 数据库: {c} 家公司, {t} 条联系方式")

    except Exception as e:
        print(f"❌ 研究失败: {e}")
        return 1

    return 0

if __name__ == "__main__":
    args = parse_args()
    domain = args.domain.strip().rstrip("/")
    rc = 0

    if args.stage in ("crawler", "all"):
        rc = research(domain)
    if args.stage in ("harvester", "all"):
        result = run_harvester(domain)
        print(f"[harvester] exit={result['exit_code']} hosts={len(result['hosts'])} ips={len(result['ips'])}")
    if args.stage in ("mx_check", "all"):
        result = run_mx_check(domain)
        print(f"[mx_check] exit={result['exit_code']} {result['output']}")
    if args.stage in ("email_pattern", "all"):
        emails = _get_known_emails(domain)
        if emails:
            result = run_email_pattern(domain, emails)
            print(f"[email_pattern] exit={result['exit_code']} {result['output']}")
        else:
            print("[email_pattern] SKIP: no known emails for domain")

    sys.exit(rc)
