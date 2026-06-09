import importlib.util
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
SRC = BASE / "src"


def load_module(module_name: str):
    path = SRC / f"{module_name}.py"
    if not path.exists():
        raise FileNotFoundError(f"missing module: {path}")
    spec = importlib.util.spec_from_file_location(module_name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# ── B2-1: parse_harvester_stdout ──

SAMPLE_HARVESTER_STDOUT = """[*] Target: emsteel.com 

[*] Searching Certspotter. 
[*] Searching Hackertarget. 
[*] Searching Rapiddns. 
[*] Searching CRTsh. 
[*] Searching Urlscan. 
[*] Searching Subdomaincenter. 

[*] ASNS found: 4
--------------------
AS19871

[*] Interesting Urls found: 3
--------------------
https://emsteel.com/
https://sch.emsteel.com/
https://www.emsteel.com/

[*] IPs found: 2
-------------------
20.190.160.131
83.111.117.235

[*] No emails found.

[*] Hosts found: 4
---------------------
ar2024.emsteel.com
sch.emsteel.com
www.emsteel.com
emsteel.com
"""


def test_parse_harvester_stdout_extracts_hosts():
    hi = load_module("harvester_integration")
    result = hi.parse_harvester_stdout(SAMPLE_HARVESTER_STDOUT)
    assert len(result["hosts"]) == 4
    assert "emsteel.com" in result["hosts"]
    assert "ar2024.emsteel.com" in result["hosts"]


def test_parse_harvester_stdout_extracts_urls():
    hi = load_module("harvester_integration")
    result = hi.parse_harvester_stdout(SAMPLE_HARVESTER_STDOUT)
    assert len(result["urls"]) == 3
    assert "https://emsteel.com/" in result["urls"]


def test_parse_harvester_stdout_extracts_ips():
    hi = load_module("harvester_integration")
    result = hi.parse_harvester_stdout(SAMPLE_HARVESTER_STDOUT)
    assert len(result["ips"]) == 2
    assert "20.190.160.131" in result["ips"]


def test_parse_harvester_stdout_handles_empty_result():
    hi = load_module("harvester_integration")
    result = hi.parse_harvester_stdout("[*] No hosts found.\n[*] No IPs found.\n[*] No emails found.")
    assert result["hosts"] == []
    assert result["ips"] == []
    assert result["urls"] == []


# ── B2-2: batch scan ──

def test_to_urls_converts_hosts_to_http_urls():
    hi = load_module("harvester_integration")
    urls = hi.hosts_to_urls(["emsteel.com", "sch.emsteel.com"])
    assert "https://emsteel.com" in urls
    assert "https://sch.emsteel.com" in urls
    assert len(urls) == 2


def test_batch_scan_summary_returns_structured_result():
    hi = load_module("harvester_integration")
    result = hi.batch_scan_summary(SAMPLE_HARVESTER_STDOUT, max_pages=1, timeout=15)
    assert result["domain"] == "emsteel.com"
    assert result["hostsFound"] == 4
    assert "totalEmails" in result
    assert "totalPhones" in result
    assert "totalSocials" in result
    assert result["pagesAttempted"] <= 1
