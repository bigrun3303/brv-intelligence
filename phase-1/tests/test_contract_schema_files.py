import json
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
CONTRACTS = BASE / "contracts"


def load_schema(name: str) -> dict:
    with (CONTRACTS / name).open("r", encoding="utf-8") as f:
        return json.load(f)


def assert_required(schema: dict, fields: list[str]) -> None:
    required = set(schema.get("required", []))
    missing = [field for field in fields if field not in required]
    assert not missing, f"missing required fields: {missing}"


def assert_enum(schema: dict, path: list[str], values: list[str]) -> None:
    node = schema
    for key in path:
        node = node[key]
    actual = set(node.get("enum", []))
    missing = [value for value in values if value not in actual]
    assert not missing, f"missing enum values at {'.'.join(path)}: {missing}"


def test_context_schema_contract():
    schema = load_schema("context.schema.json")
    assert schema["title"] == "CompanyResearchContext"
    assert_required(schema, ["schemaVersion", "contextId", "runId", "leadId", "company", "policy", "runtime"])
    assert_enum(schema, ["properties", "schemaVersion"], ["BRV0.1.0"])
    assert_enum(schema, ["properties", "runtime", "properties", "mode"], ["FULL_RESEARCH", "COMPANY_ONLY", "KEY_PERSON_ONLY", "CONTACT_ONLY", "VERIFY_ONLY", "RETRY_FAILED_ONLY"])


def test_tool_registry_schema_contract():
    schema = load_schema("tool-registry.schema.json")
    assert schema["title"] == "ToolRegistryEntry"
    assert_required(schema, ["schemaVersion", "toolName", "displayName", "enabled", "category", "runner", "requires", "produces", "constraints", "runtime"])
    assert_enum(schema, ["properties", "category"], ["WEBSITE_DISCOVERY", "DOMAIN_OSINT", "PEOPLE_DISCOVERY", "EMAIL_DISCOVERY", "EMAIL_VERIFICATION", "PHONE_VERIFICATION", "ENTITY_RESOLUTION", "PERSISTENCE"])
    assert_enum(schema, ["properties", "runner", "properties", "type"], ["SUBPROCESS", "PYTHON_MODULE", "LOCAL_HTTP", "INTERNAL"])


def test_tool_run_result_schema_contract():
    schema = load_schema("tool-run-result.schema.json")
    assert schema["title"] == "ToolRunResult"
    assert_required(schema, ["schemaVersion", "runId", "nodeId", "toolName", "status", "startedAt", "attempt", "paths"])
    assert_enum(schema, ["properties", "status"], ["SUCCESS", "PARTIAL", "FAILED", "SKIPPED", "TIMEOUT", "EMPTY", "POLICY_BLOCKED", "DISABLED"])


def test_adapter_output_schema_contract():
    schema = load_schema("adapter-output.schema.json")
    assert schema["title"] == "AdapterOutput"
    assert_required(schema, ["schemaVersion", "runId", "contextId", "nodeId", "toolName", "status", "candidates", "signals", "evidence", "quality", "errors"])
    assert_enum(schema, ["properties", "status"], ["SUCCESS", "PARTIAL", "FAILED", "SKIPPED", "TIMEOUT", "EMPTY", "POLICY_BLOCKED", "DISABLED"])


def test_entity_candidate_schema_contract():
    schema = load_schema("entity-candidate.schema.json")
    assert schema["title"] == "EntityCandidate"
    assert "oneOf" in schema
    definitions = schema["$defs"]
    for name in ["CompanyCandidate", "PersonCandidate", "ContactCandidate"]:
        assert name in definitions
    assert_enum(definitions["CandidateBase"], ["properties", "entityType"], ["COMPANY", "PERSON", "CONTACT"])
    assert_enum(definitions["CandidateBase"], ["properties", "sourceType"], ["AUTOMATED", "HUMAN", "IMPORTED", "SYSTEM_INFERRED"])


def test_evidence_schema_contract():
    schema = load_schema("evidence.schema.json")
    assert schema["title"] == "Evidence"
    assert_required(schema, ["schemaVersion", "evidenceId", "runId", "source", "evidenceType", "collectedAt"])
    assert_enum(schema, ["properties", "entityType"], ["COMPANY", "PERSON", "CONTACT"])
    assert_enum(schema, ["properties", "evidenceType"], ["WEBSITE_PAGE", "PUBLIC_PROFILE", "SEARCH_RESULT", "MAPS_LISTING", "EMAIL_OBSERVED", "EMAIL_PATTERN_INFERRED", "TARGET_FIT_SIGNAL"])
