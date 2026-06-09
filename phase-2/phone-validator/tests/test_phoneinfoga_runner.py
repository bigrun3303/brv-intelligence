import importlib.util
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
SRC = BASE / "src"
BIN_DIR = BASE / "phoneinfoga"
BIN = BIN_DIR / "phoneinfoga"


def load_module(module_name: str):
    path = SRC / f"{module_name}.py"
    if not path.exists():
        raise FileNotFoundError(f"missing module: {path}")
    spec = importlib.util.spec_from_file_location(module_name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_run_phoneinfoga_scan_emsteel_landline():
    pif = load_module("phoneinfoga_runner")
    result = pif.run_phoneinfoga_scan("+97125511187", phoneinfoga_bin=BIN, timeout=120)
    assert result["exitCode"] == 0
    assert result["phone"] == "+97125511187"
    assert "dorks" in result
    assert len(result["dorks"]) >= 20
    assert result["countryDetected"] is True


def test_run_phoneinfoga_scan_returns_error_for_missing_binary():
    pif = load_module("phoneinfoga_runner")
    result = pif.run_phoneinfoga_scan("+97125511187", phoneinfoga_bin=Path("/nonexistent/phoneinfoga"), timeout=10)
    assert result["exitCode"] != 0
    assert result["error"] is not None
    assert result["dorks"] == []


def test_capture_dork_urls_extracts_google_urls():
    pif = load_module("phoneinfoga_runner")
    sample_stdout = """
Running scan for phone number +971 2 5511187...

Results for googlesearch
Social media:
\tURL: https://www.google.com/search?q=site%3Afacebook.com+intext%3A%2297125511187%22
\tURL: https://www.google.com/search?q=site%3Atwitter.com+intext%3A%2297125511187%22
\tURL: https://www.google.com/search?q=site%3Alinkedin.com+intext%3A%2297125511187%22
Reputation:
\tURL: https://www.google.com/search?q=site%3Awhosenumber.info+intext%3A%22%2B97125511187%22
"""
    dorks = pif.capture_dork_urls(sample_stdout)
    assert len(dorks) == 4
    assert all("google.com/search" in d for d in dorks)
    assert any("facebook" in d for d in dorks)
    assert any("linkedin" in d for d in dorks)


def test_capture_dork_urls_returns_empty_for_no_google_links():
    pif = load_module("phoneinfoga_runner")
    dorks = pif.capture_dork_urls("No results found.")
    assert dorks == []
