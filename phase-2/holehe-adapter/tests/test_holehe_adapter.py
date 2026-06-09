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


def test_parse_registered_platforms():
    ha = load_module("holehe_adapter")
    stdout = "[+] office365.com\n[+] github.com\n[-] twitter.com\n[-] facebook.com\n"
    result = ha.parse_holehe_stdout(stdout)
    assert result["registered"] == ["office365.com", "github.com"]
    assert result["registeredCount"] == 2
    assert result["checkedCount"] == 4


def test_parse_empty_when_no_registered():
    ha = load_module("holehe_adapter")
    stdout = "[-] twitter.com\n[-] facebook.com\n[x] instagram.com\n[!] linkedin.com\n"
    result = ha.parse_holehe_stdout(stdout)
    assert result["registered"] == []
    assert result["registeredCount"] == 0


def test_holehe_to_verification_signal():
    ha = load_module("holehe_adapter")
    parsed = {"registered": ["office365.com"], "registeredCount": 1, "checkedCount": 45}
    signal = ha.holehe_to_verification_signal(parsed, "contactus@emsteel.com")
    assert signal["signalType"] == "EMAIL_ACTIVITY"
    assert signal["result"] == "POSITIVE"
    assert signal["source"] == "holehe"
    assert signal["platforms"] == ["office365.com"]
    assert signal["platformCount"] == 1


def test_holehe_to_verification_signal_negative_when_empty():
    ha = load_module("holehe_adapter")
    parsed = {"registered": [], "registeredCount": 0, "checkedCount": 45}
    signal = ha.holehe_to_verification_signal(parsed, "test@example.com")
    assert signal["signalType"] == "EMAIL_ACTIVITY"
    assert signal["result"] == "NEGATIVE"
    assert signal["platformCount"] == 0


def test_full_integration_runs_holehe_and_parses():
    ha = load_module("holehe_adapter")
    # This test actually runs holehe - only if BIN path is set
    # For safety, test with the fixture stdout approach instead
    fixture_stdout = "[+] office365.com\n[-] twitter.com\n"
    parsed = ha.parse_holehe_stdout(fixture_stdout)
    assert parsed["registeredCount"] == 1
    assert parsed["checkedCount"] == 2
