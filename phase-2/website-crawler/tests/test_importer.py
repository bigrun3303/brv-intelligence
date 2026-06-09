import importlib.util, sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
SRC = BASE / "src"
sys.path.insert(0, str(SRC))


def load_module(module_name: str):
    path = SRC / f"{module_name}.py"
    if not path.exists():
        raise FileNotFoundError(f"missing module: {path}")
    spec = importlib.util.spec_from_file_location(module_name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


MOCK_PROFILE = {
    "name": "Everardo Sanchez Banuet",
    "title": "EMSTEEL Group",
    "linkedin_url": "https://www.linkedin.com/in/everardo-sanchez-banuet",
    "extraction_status": "success",
}

KNOWN_EMAILS = ["david.brown@emsteel.com", "sarah.ali@emsteel.com", "contactus@emsteel.com"]


def test_extract_profile_info_from_url_returns_person():
    li = load_module("linkedin_importer")
    # Test with mock data instead of real CloakBrowser
    person = li.extract_profile_info(MOCK_PROFILE)
    assert person["name"] == "Everardo Sanchez Banuet"
    assert person["title"] == "EMSTEEL Group"
    assert person["source"] == "linkedin_import"


def test_generate_and_validate_email_pipeline():
    li = load_module("linkedin_importer")
    person = li.extract_profile_info(MOCK_PROFILE)
    result = li.generate_and_validate_email(
        person=person,
        domain="emsteel.com",
        known_emails=KNOWN_EMAILS,
    )
    assert "email_candidates" in result
    assert len(result["email_candidates"]) >= 1
    assert "everardo" in result["email_candidates"][0]["email"].lower()
    assert result["mx_exists"] is True


def test_import_pipeline_returns_full_result():
    li = load_module("linkedin_importer")
    result = li.import_pipeline(
        profile_data=MOCK_PROFILE,
        domain="emsteel.com",
        known_emails=KNOWN_EMAILS,
    )
    assert result["status"] == "success"
    assert result["person"]["name"] == "Everardo Sanchez Banuet"
    assert len(result["email_candidates"]) >= 1
    assert result["mx_exists"] is True
    assert result["email_pattern"]["pattern"] == "first.last"
