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


def test_mx_check_emsteel_has_mail_server():
    mx = load_module("mx_check")
    result = mx.mx_check("emsteel.com", timeout=15)
    assert result["mxExists"] is True
    assert result["domain"] == "emsteel.com"
    assert result["checkMethod"] in ("dig", "smtp", "socket")


def test_mx_check_returns_mx_records_from_dig(monkeypatch):
    mx = load_module("mx_check")

    class FakeProcess:
        stdout = "10 mx1.example.com.\n20 mx2.example.com.\n"

    def fake_run(*args, **kwargs):
        return FakeProcess()

    monkeypatch.setattr(mx.subprocess, "run", fake_run)
    result = mx.mx_check("example.com", timeout=15)
    assert result["mxExists"] is True
    assert result["mxRecords"] == ["10 mx1.example.com.", "20 mx2.example.com."]
    assert result["checkMethod"] == "dig"


def test_mx_check_degrades_when_dig_is_unavailable(monkeypatch):
    mx = load_module("mx_check")

    def fake_run(*args, **kwargs):
        raise FileNotFoundError("dig")

    monkeypatch.setattr(mx.subprocess, "run", fake_run)
    result = mx.mx_check("emsteel.com", timeout=5)
    assert "mxExists" in result
    assert "mxRecords" in result
    assert result["checkMethod"] in ("smtp", "socket", "none")
    assert result["error"] is None


def test_mx_check_nonexistent_domain_does_not_crash():
    mx = load_module("mx_check")
    # Some DNS environments rewrite NXDOMAIN, so we can't assert mxExists=False
    # But it should never crash and should return valid structure
    result = mx.mx_check("this-domain-definitely-does-not-exist-99999.com", timeout=10)
    assert "mxExists" in result
    assert result["domain"] == "this-domain-definitely-does-not-exist-99999.com"
    assert result["checkMethod"] in ("smtp", "socket", "none")
    assert result["error"] is None


def test_mx_check_returns_structured_result():
    mx = load_module("mx_check")
    result = mx.mx_check("emsteel.com", timeout=15)
    assert "mxExists" in result
    assert "domain" in result
    assert "checkMethod" in result
    assert "error" in result
    assert "elapsedSeconds" in result
    assert isinstance(result["elapsedSeconds"], float)


def test_mx_check_handles_timeout_gracefully():
    mx = load_module("mx_check")
    result = mx.mx_check("emsteel.com", timeout=1)
    # Should not crash even with short timeout
    assert "mxExists" in result
    assert "error" in result
