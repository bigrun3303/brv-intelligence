"""Email pattern learning — standalone tests."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from email_pattern import learn_pattern, generate_email

def test_learns_first_last():
    """david.brown@example.com → pattern='first.last'"""
    emails = ["david.brown@example.com", "sarah.ali@example.com"]
    result = learn_pattern(emails)
    assert result["pattern"] == "first.last"
    assert result["confidence"] > 0.5

def test_learns_flast():
    """dbrown@example.com → pattern='flast'"""
    emails = ["dbrown@example.com"]
    result = learn_pattern(emails)
    assert result["pattern"] == "flast"

def test_returns_unknown_for_generic_only():
    """Only generic emails → pattern='unknown'"""
    result = learn_pattern(["info@example.com", "sales@example.com", "contact@example.com"])
    assert result["pattern"] == "unknown"
    assert result["confidence"] == 0.0
    assert "examples" in result


def test_generic_emails_do_not_create_person_pattern():
    result = learn_pattern(["info@example.com", "sales@example.com", "contact@example.com"])
    generated = generate_email("David Brown", "example.com", result)
    assert result["pattern"] == "unknown"
    assert generated["candidates"] == []

def test_empty_emails_returns_unknown():
    result = learn_pattern([])
    assert result["pattern"] == "unknown"
    assert result["confidence"] == 0.0

def test_generate_email_first_last():
    """Given first.last pattern, generates candidate email."""
    result = generate_email(
        "david brown", "example.com",
        {"pattern": "first.last", "confidence": 0.8}
    )
    assert result["domain"] == "example.com"
    assert "david.brown@example.com" in result["candidates"]

def test_generate_email_unknown_pattern_gives_empty():
    result = generate_email(
        "david brown", "example.com",
        {"pattern": "unknown", "confidence": 0.0}
    )
    assert result["candidates"] == []


def test_failed_pattern_generates_next_candidate():
    result = generate_email(
        "david brown",
        "example.com",
        {"pattern": "first.last", "confidence": 0.8, "failure_count": 3},
    )
    assert "david.brown@example.com" not in result["candidates"]
    assert "dbrown@example.com" in result["candidates"] or "davidbrown@example.com" in result["candidates"]
