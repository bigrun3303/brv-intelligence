"""Email pattern feedback scoring tests."""
import importlib.util
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
SRC = BASE / "src"


def load_module(module_name: str):
    path = SRC / f"{module_name}.py"
    spec = importlib.util.spec_from_file_location(module_name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_positive_signal_increments_success_and_score():
    feedback = load_module("pattern_feedback")
    pattern = {
        "pattern_type": "first.last",
        "evidence_count": 1,
        "success_count": 0,
        "failure_count": 0,
        "score": 0.4,
    }
    result = feedback.apply_feedback(pattern, {"signal": "holehe_registered", "polarity": "supporting"})
    assert result["success_count"] == 1
    assert result["failure_count"] == 0
    assert result["evidence_count"] == 2
    assert result["score"] > 0.4
    assert result["status"] == "supported"


def test_negative_signal_decrements_score_without_declaring_impossible():
    feedback = load_module("pattern_feedback")
    pattern = {
        "pattern_type": "first.last",
        "evidence_count": 1,
        "success_count": 0,
        "failure_count": 0,
        "score": 0.4,
    }
    result = feedback.apply_feedback(pattern, {"signal": "validator_no_result", "polarity": "opposing"})
    assert result["success_count"] == 0
    assert result["failure_count"] == 1
    assert result["evidence_count"] == 2
    assert result["score"] < 0.4
    assert result["status"] == "candidate"
    assert result["is_impossible"] is False
