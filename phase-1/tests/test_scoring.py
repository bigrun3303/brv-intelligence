import importlib.util
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
SRC = BASE / "src"
RAW = BASE / "samples" / "raw_outputs"


def load_module(module_name: str):
    path = SRC / f"{module_name}.py"
    if not path.exists():
        raise FileNotFoundError(f"missing module: {path}")
    spec = importlib.util.spec_from_file_location(module_name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def resolved_entities():
    brv_adapter = load_module("brv_adapter")
    brv_entities = load_module("brv_entities")

    website_output = brv_adapter.adapt_website_builtin(
        RAW / "website_builtin_success.json",
        run_id="run_101",
        node_id="website.discovery",
    )
    crosslinked_output = brv_adapter.adapt_crosslinked(
        RAW / "crosslinked_success.json",
        run_id="run_101",
        node_id="people.crosslinked",
    )

    return {
        "companies": brv_entities.merge_companies(website_output["candidates"]["companies"]),
        "people": brv_entities.merge_people(crosslinked_output["candidates"]["people"]),
        "contacts": brv_entities.merge_contacts(website_output["candidates"]["contacts"]),
    }


def test_score_company_returns_explainable_breakdown():
    brv_scoring = load_module("brv_scoring")
    company = resolved_entities()["companies"][0]

    result = brv_scoring.score_company(company)

    assert result["entityType"] == "RESOLVED_COMPANY"
    assert result["resolvedEntityKey"] == "company:domain:abcsteel.com"
    assert result["score"] == 60
    assert result["breakdown"] == {
        "domain": 20,
        "website": 20,
        "country": 10,
        "sourceCount": 10,
    }


def test_score_person_prioritizes_procurement_title():
    brv_scoring = load_module("brv_scoring")
    people = resolved_entities()["people"]
    david = next(person for person in people if person["name"] == "David Brown")
    sarah = next(person for person in people if person["name"] == "Sarah Ali")

    david_score = brv_scoring.score_person(david)
    sarah_score = brv_scoring.score_person(sarah)

    assert david_score["entityType"] == "RESOLVED_PERSON"
    assert david_score["resolvedEntityKey"] == "person:david_brown:abc_building_materials_llc"
    assert david_score["score"] > sarah_score["score"]
    assert david_score["breakdown"]["titleIntent"] == 40
    assert david_score["breakdown"]["seniority"] == 10


def test_score_contact_scores_email_and_phone_contacts():
    brv_scoring = load_module("brv_scoring")
    contacts = resolved_entities()["contacts"]
    email = next(contact for contact in contacts if contact["contactType"] == "EMAIL")
    phone = next(contact for contact in contacts if contact["contactType"] == "PHONE")

    email_score = brv_scoring.score_contact(email, company_domain="abcsteel.com")
    phone_score = brv_scoring.score_contact(phone, company_domain="abcsteel.com")

    assert email_score["entityType"] == "RESOLVED_CONTACT"
    assert email_score["resolvedEntityKey"] == "contact:email:sales@abcsteel.com"
    assert email_score["score"] == 40
    assert email_score["breakdown"] == {
        "type": 20,
        "domainMatch": 20,
        "sourceCount": 0,
    }
    assert phone_score["resolvedEntityKey"].startswith("contact:phone:")
    assert phone_score["score"] == 20
