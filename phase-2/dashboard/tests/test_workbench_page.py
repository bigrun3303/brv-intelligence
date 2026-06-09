"""Static contract tests for investigation workbench Streamlit page."""
from pathlib import Path

PAGE = Path(__file__).resolve().parents[1] / "pages" / "4_调查工作台.py"


def test_workbench_page_contains_required_ui_sections():
    text = PAGE.read_text(encoding="utf-8")

    for label in ["调查工作台", "候选人卡片", "邮箱推测卡片", "证据链", "人工复核队列"]:
        assert label in text


def test_workbench_page_calls_workbench_and_status_api():
    text = PAGE.read_text(encoding="utf-8")

    assert "/api/cases/{case_id}/workbench" in text
    assert "/api/candidates/{candidate_id}/status" in text
    assert "supported" in text
    assert "rejected" in text
