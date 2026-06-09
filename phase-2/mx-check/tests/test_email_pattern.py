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


def test_learn_pattern_first_dot_last():
    ep = load_module("email_pattern")
    known = [
        "david.brown@emsteel.com",
        "sarah.ali@emsteel.com",
        "michael.lee@emsteel.com",
    ]
    result = ep.learn_pattern(known)
    assert result["pattern"] == "first.last"
    assert result["confidence"] == 1.0


def test_learn_pattern_flast():
    ep = load_module("email_pattern")
    known = ["dbrown@company.com", "sali@company.com"]
    result = ep.learn_pattern(known)
    assert result["pattern"] == "flast"
    assert result["confidence"] == 1.0


def test_learn_pattern_unknown_when_only_generic():
    ep = load_module("email_pattern")
    known = ["sales@company.com", "info@company.com", "contact@company.com"]
    result = ep.learn_pattern(known)
    assert result["pattern"] == "unknown"
    assert result["confidence"] == 0.0


def test_learn_pattern_returns_examples():
    ep = load_module("email_pattern")
    known = ["david.brown@emsteel.com", "sarah.ali@emsteel.com"]
    result = ep.learn_pattern(known)
    assert "examples" in result
    assert len(result["examples"]) == 2


def test_generate_email_first_dot_last():
    ep = load_module("email_pattern")
    pattern = {"pattern": "first.last", "confidence": 0.8}
    result = ep.generate_email("David Brown", "emsteel.com", pattern)
    assert result["candidates"] == ["david.brown@emsteel.com"]
    assert result["domain"] == "emsteel.com"


def test_generate_email_flast():
    ep = load_module("email_pattern")
    pattern = {"pattern": "flast", "confidence": 1.0}
    result = ep.generate_email("David Brown", "company.com", pattern)
    assert "dbrown@company.com" in result["candidates"]


def test_generate_email_unknown_pattern_returns_empty():
    ep = load_module("email_pattern")
    pattern = {"pattern": "unknown", "confidence": 0.0}
    result = ep.generate_email("David Brown", "company.com", pattern)
    assert result["candidates"] == []
