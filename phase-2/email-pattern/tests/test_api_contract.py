"""Email pattern public API contract tests."""
import importlib.util
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
SRC = BASE / "src"


def load_email_pattern():
    path = SRC / "email_pattern.py"
    spec = importlib.util.spec_from_file_location("email_pattern", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_email_pattern_exports_required_functions():
    module = load_email_pattern()
    assert callable(module.learn_pattern)
    assert callable(module.generate_email)

    learned = module.learn_pattern(["david.brown@example.com"])
    assert isinstance(learned, dict)
    assert "pattern" in learned
    assert "confidence" in learned

    generated = module.generate_email("David Brown", "example.com", learned)
    assert isinstance(generated, dict)
    assert "candidates" in generated
