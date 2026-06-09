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


def assert_adapter_does_not_emit_final_decisions(output: dict):
    forbidden_top_level = {"finalScore", "recommendation", "resolvedEntities"}
    assert not (forbidden_top_level & set(output.keys()))
    for group in output["candidates"].values():
        for candidate in group:
            assert "finalScore" not in candidate
            assert "resolvedEntityKey" not in candidate
            assert candidate["sourceType"] == "AUTOMATED"


def test_website_adapter_converts_raw_output_to_adapter_output():
    brv_adapter = load_module("brv_adapter")
    raw_path = RAW / "website_builtin_success.json"

    output = brv_adapter.adapt_website_builtin(raw_path, run_id="run_101", node_id="website.discovery")

    assert output["schemaVersion"] == "BRV0.1.0"
    assert output["runId"] == "run_101"
    assert output["nodeId"] == "website.discovery"
    assert output["toolName"] == "website_builtin"
    assert output["status"] == "SUCCESS"

    candidates = output["candidates"]
    assert len(candidates["companies"]) == 1
    assert candidates["companies"][0]["entityType"] == "COMPANY"
    assert candidates["companies"][0]["name"] == "ABC Building Materials LLC"
    assert candidates["companies"][0]["domain"] == "abcsteel.com"

    assert len(candidates["contacts"]) >= 2
    contact_types = {contact["contactType"] for contact in candidates["contacts"]}
    assert "EMAIL" in contact_types
    assert "PHONE" in contact_types
    contact_values = {contact["value"] for contact in candidates["contacts"]}
    assert "sales@abcsteel.com" in contact_values
    assert "+971 50 123 4567" in contact_values

    evidence = output["evidence"]
    assert len(evidence) >= 2
    assert evidence[0]["source"] == "website_builtin"
    assert evidence[0]["evidenceType"] == "WEBPAGE_SNIPPET"
    assert evidence[0]["runId"] == "run_101"
    assert evidence[0]["url"].startswith("https://www.abcsteel.com")

    assert output["signals"] == []
    assert output["errors"] == []


def test_website_adapter_does_not_emit_final_scores_or_resolved_entities():
    brv_adapter = load_module("brv_adapter")
    raw_path = RAW / "website_builtin_success.json"

    output = brv_adapter.adapt_website_builtin(raw_path, run_id="run_101", node_id="website.discovery")

    assert_adapter_does_not_emit_final_decisions(output)


def test_emailfinder_adapter_converts_raw_output_to_adapter_output():
    brv_adapter = load_module("brv_adapter")
    raw_path = RAW / "emailfinder_success.json"

    output = brv_adapter.adapt_emailfinder(raw_path, run_id="run_101", node_id="email.discovery_emailfinder")

    assert output["schemaVersion"] == "BRV0.1.0"
    assert output["runId"] == "run_101"
    assert output["nodeId"] == "email.discovery_emailfinder"
    assert output["toolName"] == "emailfinder"
    assert output["status"] == "SUCCESS"

    candidates = output["candidates"]
    assert candidates["companies"] == []
    assert candidates["people"] == []
    assert len(candidates["contacts"]) >= 3

    emails = {contact["value"] for contact in candidates["contacts"]}
    assert "sales@abcsteel.com" in emails
    assert "procurement@abcsteel.com" in emails
    assert "david.brown@abcsteel.com" in emails
    assert {contact["contactType"] for contact in candidates["contacts"]} == {"EMAIL"}

    signals = output["signals"]
    assert len(signals) >= 1
    assert signals[0]["signalType"] == "EMAIL_PATTERN"
    assert signals[0]["pattern"] == "first.last"
    assert signals[0]["source"] == "emailfinder"

    evidence = output["evidence"]
    assert len(evidence) >= 1
    assert evidence[0]["source"] == "emailfinder"
    assert evidence[0]["evidenceType"] == "WEBPAGE_SNIPPET"
    assert evidence[0]["runId"] == "run_101"
    assert "procurement@abcsteel.com" in evidence[0]["snippet"]

    assert output["errors"] == []


def test_emailfinder_adapter_does_not_emit_final_scores_or_resolved_entities():
    brv_adapter = load_module("brv_adapter")
    raw_path = RAW / "emailfinder_success.json"

    output = brv_adapter.adapt_emailfinder(raw_path, run_id="run_101", node_id="email.discovery_emailfinder")

    assert_adapter_does_not_emit_final_decisions(output)


def test_crosslinked_adapter_converts_raw_output_to_adapter_output():
    brv_adapter = load_module("brv_adapter")
    raw_path = RAW / "crosslinked_success.json"

    output = brv_adapter.adapt_crosslinked(raw_path, run_id="run_101", node_id="people.crosslinked")

    assert output["schemaVersion"] == "BRV0.1.0"
    assert output["runId"] == "run_101"
    assert output["nodeId"] == "people.crosslinked"
    assert output["toolName"] == "crosslinked"
    assert output["status"] == "SUCCESS"

    candidates = output["candidates"]
    assert candidates["companies"] == []
    assert candidates["contacts"] == []
    assert len(candidates["people"]) >= 2

    names = {person["name"] for person in candidates["people"]}
    titles = {person["title"] for person in candidates["people"]}
    assert "David Brown" in names
    assert "Sarah Ali" in names
    assert "Procurement Manager" in titles
    assert "Supply Chain Manager" in titles
    assert {person["entityType"] for person in candidates["people"]} == {"PERSON"}

    signals = output["signals"]
    assert len(signals) >= 1
    assert signals[0]["signalType"] == "EMAIL_PATTERN"
    assert signals[0]["pattern"] == "first.last"
    assert signals[0]["source"] == "crosslinked"

    evidence = output["evidence"]
    assert len(evidence) >= 1
    assert evidence[0]["source"] == "crosslinked"
    assert evidence[0]["evidenceType"] == "LINKEDIN_PUBLIC_SNIPPET"
    assert evidence[0]["runId"] == "run_101"
    assert "David Brown" in evidence[0]["snippet"]

    assert output["errors"] == []


def test_crosslinked_adapter_does_not_emit_final_scores_or_resolved_entities():
    brv_adapter = load_module("brv_adapter")
    raw_path = RAW / "crosslinked_success.json"

    output = brv_adapter.adapt_crosslinked(raw_path, run_id="run_101", node_id="people.crosslinked")

    assert_adapter_does_not_emit_final_decisions(output)
