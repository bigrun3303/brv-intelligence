import importlib.util
import json
import tempfile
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


def build_phase1_payload():
    brv_adapter = load_module("brv_adapter")
    brv_entities = load_module("brv_entities")
    brv_scoring = load_module("brv_scoring")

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

    companies = brv_entities.merge_companies(website_output["candidates"]["companies"])
    people = brv_entities.merge_people(crosslinked_output["candidates"]["people"])
    contacts = brv_entities.merge_contacts(website_output["candidates"]["contacts"])

    scores = {
        "companies": [brv_scoring.score_company(company) for company in companies],
        "people": [brv_scoring.score_person(person) for person in people],
        "contacts": [brv_scoring.score_contact(contact, company_domain="abcsteel.com") for contact in contacts],
    }
    return {"companies": companies, "people": people, "contacts": contacts}, scores


def test_write_phase1_results_creates_run_scoped_json():
    persistence = load_module("brv_persistence")
    resolved, scores = build_phase1_payload()

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        output_path = persistence.write_phase1_results(
            run_id="run_101",
            resolved=resolved,
            scores=scores,
            output_dir=tmp_path,
        )

        assert output_path == tmp_path / "run_101" / "phase1_results.json"
        assert output_path.exists()
        data = json.loads(output_path.read_text(encoding="utf-8"))
        assert data["schemaVersion"] == "BRV0.1.0"
        assert data["runId"] == "run_101"
        assert data["resolved"]["companies"][0]["resolvedEntityKey"] == "company:domain:abcsteel.com"
        assert data["resolved"]["people"][0]["entityType"] == "RESOLVED_PERSON"
        assert data["resolved"]["contacts"][0]["entityType"] == "RESOLVED_CONTACT"
        assert data["scores"]["companies"][0]["score"] == 60
        assert data["scores"]["people"]
        assert data["scores"]["contacts"]


def test_write_phase1_results_is_idempotent_for_same_run_id():
    persistence = load_module("brv_persistence")
    resolved, scores = build_phase1_payload()

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        first_path = persistence.write_phase1_results("run_101", resolved, scores, tmp_path)
        second_path = persistence.write_phase1_results("run_101", resolved, scores, tmp_path)

        assert first_path == second_path
        data = json.loads(second_path.read_text(encoding="utf-8"))
        assert data["runId"] == "run_101"
        assert len(data["resolved"]["companies"]) == 1
