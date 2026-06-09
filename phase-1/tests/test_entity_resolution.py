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


def website_adapter_output():
    brv_adapter = load_module("brv_adapter")
    return brv_adapter.adapt_website_builtin(
        RAW / "website_builtin_success.json",
        run_id="run_101",
        node_id="website.discovery",
    )


def crosslinked_adapter_output():
    brv_adapter = load_module("brv_adapter")
    return brv_adapter.adapt_crosslinked(
        RAW / "crosslinked_success.json",
        run_id="run_101",
        node_id="people.crosslinked",
    )


def website_company_candidate():
    return website_adapter_output()["candidates"]["companies"][0]


def website_contact_candidates():
    return website_adapter_output()["candidates"]["contacts"]


def crosslinked_person_candidates():
    return crosslinked_adapter_output()["candidates"]["people"]


def test_merge_companies_deduplicates_same_domain():
    brv_entities = load_module("brv_entities")
    first = website_company_candidate()
    second = dict(first)
    second["candidateId"] = "company_duplicate_abcsteel"
    second["name"] = "ABC Building Materials"
    second["source"] = "emailfinder"

    resolved = brv_entities.merge_companies([first, second])

    assert len(resolved) == 1
    company = resolved[0]
    assert company["entityType"] == "RESOLVED_COMPANY"
    assert company["resolvedEntityKey"] == "company:domain:abcsteel.com"
    assert company["domain"] == "abcsteel.com"
    assert company["name"] == "ABC Building Materials LLC"
    assert set(company["candidateIds"]) == {first["candidateId"], second["candidateId"]}
    assert set(company["sources"]) == {"website_builtin", "emailfinder"}


def test_merge_companies_keeps_different_domains_separate():
    brv_entities = load_module("brv_entities")
    first = website_company_candidate()
    second = dict(first)
    second["candidateId"] = "company_other_domain"
    second["domain"] = "othersteel.com"
    second["provisionalEntityKey"] = "company:domain:othersteel.com"

    resolved = brv_entities.merge_companies([first, second])

    keys = {company["resolvedEntityKey"] for company in resolved}
    assert keys == {"company:domain:abcsteel.com", "company:domain:othersteel.com"}


def test_merge_contacts_deduplicates_email_case_insensitive():
    brv_entities = load_module("brv_entities")
    first = next(contact for contact in website_contact_candidates() if contact["contactType"] == "EMAIL")
    second = dict(first)
    second["candidateId"] = "contact_email_duplicate_sales"
    second["value"] = "Sales@ABCSteel.com"
    second["source"] = "emailfinder"

    resolved = brv_entities.merge_contacts([first, second])

    assert len(resolved) == 1
    contact = resolved[0]
    assert contact["entityType"] == "RESOLVED_CONTACT"
    assert contact["resolvedEntityKey"] == "contact:email:sales@abcsteel.com"
    assert contact["contactType"] == "EMAIL"
    assert contact["value"] == "sales@abcsteel.com"
    assert set(contact["candidateIds"]) == {first["candidateId"], second["candidateId"]}
    assert set(contact["sources"]) == {"website_builtin", "emailfinder"}


def test_merge_contacts_keeps_email_and_phone_separate():
    brv_entities = load_module("brv_entities")
    contacts = website_contact_candidates()

    resolved = brv_entities.merge_contacts(contacts)

    keys = {contact["resolvedEntityKey"] for contact in resolved}
    assert "contact:email:sales@abcsteel.com" in keys
    assert any(key.startswith("contact:phone:") for key in keys)


def test_merge_people_deduplicates_same_normalized_name_and_company():
    brv_entities = load_module("brv_entities")
    first = next(person for person in crosslinked_person_candidates() if person["name"] == "David Brown")
    second = dict(first)
    second["candidateId"] = "person_duplicate_david_brown"
    second["name"] = "david brown"
    second["source"] = "website_news"

    resolved = brv_entities.merge_people([first, second])

    assert len(resolved) == 1
    person = resolved[0]
    assert person["entityType"] == "RESOLVED_PERSON"
    assert person["resolvedEntityKey"] == "person:david_brown:abc_building_materials_llc"
    assert person["name"] == "David Brown"
    assert person["company"] == "ABC Building Materials LLC"
    assert person["title"] == "Procurement Manager"
    assert set(person["candidateIds"]) == {first["candidateId"], second["candidateId"]}
    assert set(person["sources"]) == {"crosslinked", "website_news"}


def test_merge_people_keeps_different_people_separate():
    brv_entities = load_module("brv_entities")
    resolved = brv_entities.merge_people(crosslinked_person_candidates())

    keys = {person["resolvedEntityKey"] for person in resolved}
    assert keys == {
        "person:david_brown:abc_building_materials_llc",
        "person:sarah_ali:abc_building_materials_llc",
    }
