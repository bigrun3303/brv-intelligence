"""Static contract tests for stable research Streamlit UI."""
from pathlib import Path

PAGE = Path(__file__).resolve().parents[1] / "pages" / "1_研究.py"


def test_research_page_uses_async_research_flow():
    text = PAGE.read_text(encoding="utf-8")

    assert "/api/research" in text
    assert "/api/runs" in text
    assert "BRV_API_URL" in text
    assert "timeout=10" in text
    assert "accepted" in text
    assert "queued" in text
    assert "running" in text


def test_research_page_has_stable_button_keys_and_no_status_blocking_timeout():
    text = PAGE.read_text(encoding="utf-8")

    assert "key=\"start_research_button\"" in text
    assert "key=\"refresh_research_status\"" in text
    assert "timeout=120" not in text
