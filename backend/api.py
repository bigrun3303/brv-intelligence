"""BRV REST API — FastAPI application."""
import sys
from pathlib import Path
BRV_BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BRV_BASE / "data_base"))

import os
import sqlite3
import uuid
from datetime import datetime, timezone
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from models import (
    CandidateStatusUpdate,
    CaseCreate,
    CaseOut,
    CompanyOut,
    CompanyUpdate,
    ContactOut,
    ContactUpdate,
    EvidenceCreate,
    EvidenceOut,
    LinkedinImportCreate,
    PersonOut,
    ResearchRequest,
)
from init_db import verify_schema

app = FastAPI(title="BRV API", version="1.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

def get_db_path():
    override = os.environ.get("BRV_DB_PATH")
    if override:
        return Path(override)
    return BRV_BASE / "data_base" / "brv.db"


def get_conn():
    conn = sqlite3.connect(str(get_db_path()))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def _health_payload():
    db_path = get_db_path()
    try:
        conn = get_conn()
        schema = verify_schema(conn)
        conn.close()
    except Exception:
        return {
            "status": "error",
            "version": "brv-api-1.1",
            "db": {
                "path": str(db_path),
                "connected": False,
                "schemaValid": False,
                "missingTables": [],
                "missingColumns": {},
            },
        }

    return {
        "status": "ok" if schema["schemaValid"] else "degraded",
        "version": "brv-api-1.1",
        "db": {
            "path": str(db_path),
            "connected": True,
            "schemaValid": schema["schemaValid"],
            "missingTables": schema["missingTables"],
            "missingColumns": schema["missingColumns"],
        },
    }


@app.get("/api/health")
def api_health():
    return _health_payload()


@app.get("/health")
def health():
    payload = _health_payload()
    return {"status": payload["status"]}

# ═══════════ Case + Evidence Blackboard ═══════════

def utc_now():
    return datetime.now(timezone.utc).isoformat()


def _linkedin_normalized_key(profile_url: str) -> str:
    slug = profile_url.rstrip("/").split("/in/", 1)[1].split("/", 1)[0]
    return f"linkedin:{slug.lower()}"


def _evidence_for_candidate(conn, case_id: str, candidate_id: str) -> list[dict]:
    rows = conn.execute(
        """SELECT tool_name, evidence_type, source_url, snippet, signal
        FROM brv_blackboard_evidence
        WHERE case_id=? AND candidate_id=?
        ORDER BY id ASC""",
        (case_id, candidate_id),
    ).fetchall()
    return [dict(row) for row in rows]


def _title_from_evidence(evidence: list[dict]) -> str | None:
    for item in evidence:
        if item.get("evidence_type") in {"PERSON_TITLE", "PERSON_CANDIDATE"} and item.get("snippet"):
            return item["snippet"]
    return None


def _email_pattern(evidence: list[dict]) -> str | None:
    for item in evidence:
        signal = item.get("signal") or ""
        if signal.startswith("pattern:"):
            return signal.split(":", 1)[1]
    return None


@app.post("/api/cases", response_model=CaseOut)
def create_case(data: CaseCreate):
    case_id = f"case_{uuid.uuid4().hex[:12]}"
    timestamp = utc_now()
    conn = get_conn()
    conn.execute(
        """INSERT INTO brv_cases
        (case_id, domain, company_name, region, product_context, status, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            case_id,
            data.domain,
            data.company_name,
            data.region,
            data.product_context,
            "open",
            timestamp,
            timestamp,
        ),
    )
    conn.commit()
    row = conn.execute(
        "SELECT id, case_id, domain, company_name, region, product_context, status FROM brv_cases WHERE case_id=?",
        (case_id,),
    ).fetchone()
    conn.close()
    return dict(row)


@app.post("/api/cases/{case_id}/evidence", response_model=EvidenceOut)
def add_case_evidence(case_id: str, data: EvidenceCreate):
    conn = get_conn()
    case_row = conn.execute("SELECT case_id FROM brv_cases WHERE case_id=?", (case_id,)).fetchone()
    if not case_row:
        conn.close()
        raise HTTPException(404, "Case not found")
    if data.candidate_id:
        candidate_row = conn.execute(
            "SELECT candidate_id FROM brv_entity_candidates WHERE candidate_id=? AND case_id=?",
            (data.candidate_id, case_id),
        ).fetchone()
        if not candidate_row:
            conn.close()
            raise HTTPException(404, "Candidate not found")
    captured_at = utc_now()
    cursor = conn.execute(
        """INSERT INTO brv_blackboard_evidence
        (case_id, candidate_id, tool_name, evidence_type, source_url, snippet, signal, polarity, confidence_delta, captured_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            case_id,
            data.candidate_id,
            data.tool_name,
            data.evidence_type,
            data.source_url,
            data.snippet,
            data.signal,
            data.polarity,
            data.confidence_delta,
            captured_at,
        ),
    )
    conn.commit()
    row = conn.execute(
        """SELECT id, case_id, candidate_id, tool_name, evidence_type, source_url, snippet, signal,
        polarity, confidence_delta, captured_at FROM brv_blackboard_evidence WHERE id=?""",
        (cursor.lastrowid,),
    ).fetchone()
    conn.close()
    return dict(row)

@app.post("/api/cases/{case_id}/email-pattern-feedback", response_model=EvidenceOut)
def add_email_pattern_feedback(case_id: str, data: EvidenceCreate):
    feedback = EvidenceCreate(
        candidate_id=data.candidate_id,
        tool_name=data.tool_name or "email_pattern_feedback",
        evidence_type="EMAIL_PATTERN_FEEDBACK",
        source_url=data.source_url,
        snippet=data.snippet,
        signal=data.signal,
        polarity=data.polarity,
        confidence_delta=data.confidence_delta,
    )
    return add_case_evidence(case_id, feedback)


@app.get("/api/cases/{case_id}/workbench")
def get_case_workbench(case_id: str):
    conn = get_conn()
    case_row = conn.execute(
        "SELECT id, case_id, domain, company_name, region, product_context, status FROM brv_cases WHERE case_id=?",
        (case_id,),
    ).fetchone()
    if not case_row:
        conn.close()
        raise HTTPException(404, "Case not found")

    candidates = conn.execute(
        """SELECT candidate_id, entity_type, display_name, status, confidence
        FROM brv_entity_candidates
        WHERE case_id=?
        ORDER BY confidence DESC, id ASC""",
        (case_id,),
    ).fetchall()

    people_cards = []
    email_cards = []
    review_queue = []
    for candidate in candidates:
        evidence = _evidence_for_candidate(conn, case_id, candidate["candidate_id"])
        source_count = len({item["tool_name"] for item in evidence})
        if candidate["entity_type"] == "PERSON":
            people_cards.append(
                {
                    "candidate_id": candidate["candidate_id"],
                    "name": candidate["display_name"],
                    "title": _title_from_evidence(evidence),
                    "companyAffinity": 1.0 if source_count else 0.0,
                    "sourceCount": source_count,
                    "confidence": candidate["confidence"],
                    "status": candidate["status"],
                    "evidence": evidence,
                }
            )
        if candidate["entity_type"] == "EMAIL":
            signals = [item["signal"] for item in evidence if item.get("signal")]
            email_cards.append(
                {
                    "candidate_id": candidate["candidate_id"],
                    "email": candidate["display_name"],
                    "pattern": _email_pattern(evidence),
                    "verificationSignals": signals,
                    "failureFeedback": [item["snippet"] for item in evidence if item.get("polarity") == "opposing"],
                    "nextCandidate": candidate["display_name"] if candidate["status"] in {"guessed", "candidate"} else None,
                    "confidence": candidate["confidence"],
                    "status": candidate["status"],
                }
            )
        if candidate["status"] == "manual_review":
            review_queue.append(
                {
                    "candidate_id": candidate["candidate_id"],
                    "display_name": candidate["display_name"],
                    "entity_type": candidate["entity_type"],
                    "status": candidate["status"],
                    "confidence": candidate["confidence"],
                }
            )
    conn.close()
    return {"case": dict(case_row), "peopleCards": people_cards, "emailCards": email_cards, "reviewQueue": review_queue}


@app.put("/api/candidates/{candidate_id}/status")
def update_candidate_status(candidate_id: str, data: CandidateStatusUpdate):
    conn = get_conn()
    existing = conn.execute("SELECT candidate_id FROM brv_entity_candidates WHERE candidate_id=?", (candidate_id,)).fetchone()
    if not existing:
        conn.close()
        raise HTTPException(404, "Candidate not found")
    conn.execute(
        "UPDATE brv_entity_candidates SET status=?, updated_at=? WHERE candidate_id=?",
        (data.status, utc_now(), candidate_id),
    )
    conn.commit()
    row = conn.execute(
        "SELECT candidate_id, entity_type, display_name, status, confidence FROM brv_entity_candidates WHERE candidate_id=?",
        (candidate_id,),
    ).fetchone()
    conn.close()
    return dict(row)


@app.post("/api/cases/{case_id}/linkedin-import")
def import_linkedin_profile(case_id: str, data: LinkedinImportCreate):
    conn = get_conn()
    case_row = conn.execute("SELECT case_id FROM brv_cases WHERE case_id=?", (case_id,)).fetchone()
    if not case_row:
        conn.close()
        raise HTTPException(404, "Case not found")

    timestamp = utc_now()
    candidate_id = f"cand_{uuid.uuid4().hex[:12]}"
    normalized_key = _linkedin_normalized_key(data.profile_url)
    cursor = conn.execute(
        """INSERT INTO brv_entity_candidates
        (case_id, candidate_id, entity_type, display_name, normalized_key, source_type, status, confidence, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (case_id, candidate_id, "PERSON", data.name, normalized_key, "IMPORTED", "manual_review", 0.45, timestamp, timestamp),
    )
    conn.execute(
        """INSERT INTO brv_blackboard_evidence
        (case_id, candidate_id, tool_name, evidence_type, source_url, snippet, signal, polarity, confidence_delta, captured_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            case_id,
            candidate_id,
            "linkedin_manual_import",
            "PERSON_CANDIDATE",
            data.profile_url,
            data.snippet or f"{data.name} - {data.title or 'LinkedIn public profile'}",
            "public_profile_url_manual_import",
            "supporting",
            0.15,
            timestamp,
        ),
    )
    conn.commit()
    row = conn.execute(
        """SELECT id, case_id, candidate_id, entity_type, display_name, normalized_key,
        source_type, status, confidence FROM brv_entity_candidates WHERE id=?""",
        (cursor.lastrowid,),
    ).fetchone()
    conn.close()
    return dict(row)

# ═══════════ Companies CRUD ═══════════

@app.get("/api/companies")
def list_companies():
    conn = get_conn()
    rows = conn.execute(
        "SELECT id, domain, name, website, country, description, status FROM brv_companies ORDER BY id DESC"
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]

@app.get("/api/companies/{company_id}")
def get_company(company_id: int):
    conn = get_conn()
    row = conn.execute("SELECT * FROM brv_companies WHERE id=?", (company_id,)).fetchone()
    conn.close()
    if not row:
        raise HTTPException(404, "Company not found")
    return dict(row)

@app.put("/api/companies/{company_id}")
def update_company(company_id: int, data: CompanyUpdate):
    conn = get_conn()
    existing = conn.execute("SELECT id FROM brv_companies WHERE id=?", (company_id,)).fetchone()
    if not existing:
        conn.close()
        raise HTTPException(404, "Company not found")
    updates = {k: v for k, v in data.model_dump().items() if v is not None}
    if updates:
        sets = ", ".join(f"{k}=?" for k in updates)
        conn.execute(f"UPDATE brv_companies SET {sets} WHERE id=?", (*updates.values(), company_id))
    conn.commit()
    row = conn.execute("SELECT * FROM brv_companies WHERE id=?", (company_id,)).fetchone()
    conn.close()
    return dict(row)

@app.delete("/api/companies/{company_id}")
def delete_company(company_id: int):
    conn = get_conn()
    existing = conn.execute("SELECT id FROM brv_companies WHERE id=?", (company_id,)).fetchone()
    if not existing:
        conn.close()
        raise HTTPException(404, "Company not found")
    conn.execute("DELETE FROM brv_companies WHERE id=?", (company_id,))
    conn.commit()
    conn.close()
    return {"deleted": company_id}

# ═══════════ Contacts + People ═══════════

@app.get("/api/companies/{company_id}/contacts")
def list_contacts(company_id: int):
    conn = get_conn()
    rows = conn.execute(
        "SELECT id, company_id, type, value, source, verification_status FROM brv_contacts WHERE company_id=?",
        (company_id,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]

@app.put("/api/contacts/{contact_id}")
def update_contact(contact_id: int, data: ContactUpdate):
    conn = get_conn()
    existing = conn.execute("SELECT id FROM brv_contacts WHERE id=?", (contact_id,)).fetchone()
    if not existing:
        conn.close()
        raise HTTPException(404, "Contact not found")
    if data.verification_status is not None:
        conn.execute("UPDATE brv_contacts SET verification_status=? WHERE id=?", (data.verification_status, contact_id))
        conn.commit()
    row = conn.execute("SELECT * FROM brv_contacts WHERE id=?", (contact_id,)).fetchone()
    conn.close()
    return dict(row)

@app.get("/api/companies/{company_id}/people")
def list_people(company_id: int):
    conn = get_conn()
    rows = conn.execute(
        "SELECT id, company_id, name, title, linkedin_url, department, seniority FROM brv_people WHERE company_id=?",
        (company_id,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]

# ═══════════ CSV Export + Research + Workflow ═══════════
import csv, io, subprocess, threading
from fastapi.responses import StreamingResponse

@app.get("/api/export/companies")
def export_companies_csv():
    conn = get_conn()
    rows = conn.execute("SELECT * FROM brv_companies").fetchall()
    conn.close()
    output = io.StringIO()
    if rows:
        writer = csv.DictWriter(output, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows([dict(r) for r in rows])
    output.seek(0)
    return StreamingResponse(
        output, media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=brv_companies.csv"}
    )

def _update_run_stages(run_id: str, status: str, stage: str | None = None,
                       summary: str | None = None, error_msg: str | None = None):
    timestamp = datetime.now(timezone.utc).isoformat()
    conn = get_conn()
    query = """UPDATE brv_workflow_runs
        SET status=?, summary=COALESCE(?, summary), error_msg=COALESCE(?, error_msg),
            finished_at=CASE WHEN ? IN ('done','failed') THEN ? ELSE finished_at END
        WHERE run_id=?"""
    params = [status, summary, error_msg, status, timestamp, run_id]
    if stage is not None:
        query += " AND stage=?"
        params.append(stage)
    conn.execute(query, params)
    conn.commit()
    conn.close()


def run_research_job(run_id: str, domain: str):
    _update_run_stages(run_id, "running")
    try:
        venv = str(BRV_BASE / "phase-2/website-crawler/.venv/bin/python")
        script = str(BRV_BASE / "phase-2/dashboard/cli_research.py")
        result = subprocess.run([venv, script, domain], capture_output=True, text=True, timeout=120)
        _update_run_stages(run_id, "done" if result.returncode == 0 else "failed", summary=f"exit:{result.returncode}", error_msg=None if result.returncode == 0 else result.stderr[-1000:])
    except Exception as e:
        _update_run_stages(run_id, "failed", error_msg=str(e))


def start_research_background(run_id: str, domain: str):
    thread = threading.Thread(target=run_research_job, args=(run_id, domain), daemon=True)
    thread.start()


@app.post("/api/research")
def trigger_research(req: ResearchRequest):
    run_id = str(uuid.uuid4())[:8]
    timestamp = datetime.now(timezone.utc).isoformat()
    conn = get_conn()
    stages = ["crawler", "harvester", "mx_check", "email_pattern"]
    for stage in stages:
        conn.execute(
            "INSERT INTO brv_workflow_runs(run_id,domain,stage,status,started_at) VALUES(?,?,?,?,?)",
            (run_id, req.domain, stage, "queued", timestamp)
        )
    conn.commit()
    conn.close()
    start_research_background(run_id, req.domain)
    return {"run_id": run_id, "status": "accepted"}

@app.get("/api/runs")
def list_runs():
    conn = get_conn()
    rows = conn.execute("SELECT * FROM brv_workflow_runs ORDER BY id DESC LIMIT 50").fetchall()
    conn.close()
    return [dict(r) for r in rows]

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8503)
