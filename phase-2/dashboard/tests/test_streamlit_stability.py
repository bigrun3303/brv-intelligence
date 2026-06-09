"""Static stability checks for Streamlit pages."""
from pathlib import Path

PAGES = Path(__file__).resolve().parents[1] / "pages"


def test_streamlit_pages_do_not_force_rerun():
    offenders = []
    for page in PAGES.glob("*.py"):
        text = page.read_text(encoding="utf-8")
        if "st.rerun(" in text:
            offenders.append(page.name)

    assert offenders == []
