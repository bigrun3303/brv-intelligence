import importlib.util
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
SRC = BASE / "src"
REGISTRY = BASE / "registry"
RUNS = BASE / "runs"


def load_module(module_name: str):
    path = SRC / f"{module_name}.py"
    if not path.exists():
        raise FileNotFoundError(f"missing module: {path}")
    spec = importlib.util.spec_from_file_location(module_name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def minimal_context():
    brv_context = load_module("brv_context")
    return brv_context.create_company_research_context({
        "leadId": 101,
        "companyName": "ABC Building Materials LLC",
        "website": "https://www.abcsteel.com/about",
        "country": "UAE",
        "productContext": "GI Coil / Rebar",
    })


def run_fixture_tool(tool_name: str, node_id: str):
    brv_registry = load_module("brv_registry")
    brv_runner = load_module("brv_runner")
    context = minimal_context()
    entry = brv_registry.load_registry_entry(REGISTRY / f"{tool_name}.yaml")
    input_view = brv_registry.build_tool_input_view(context, entry)
    node = {
        "nodeId": node_id,
        "toolName": tool_name,
        "stage": "STAGE_TEST",
    }
    return brv_runner.run_fake_tool(node, entry, input_view, runs_dir=RUNS), context


def test_fake_runner_returns_success_tool_run_result_for_website_builtin():
    result, context = run_fixture_tool("website_builtin", "website.discovery")

    assert result["schemaVersion"] == "BRV0.1.0"
    assert result["status"] == "SUCCESS"
    assert result["runId"] == context["runId"]
    assert result["nodeId"] == "website.discovery"
    assert result["toolName"] == "website_builtin"
    assert result["startedAt"]
    assert result["finishedAt"]
    assert isinstance(result["durationMs"], int)
    assert result["rawOutputPath"].endswith("website_builtin_success.json")
    assert Path(result["rawOutputPath"]).exists()
    assert result["error"] is None


def test_fake_runner_returns_success_for_emailfinder_fixture():
    result, context = run_fixture_tool("emailfinder", "email.discovery_emailfinder")

    assert result["status"] == "SUCCESS"
    assert result["runId"] == context["runId"]
    assert result["nodeId"] == "email.discovery_emailfinder"
    assert result["toolName"] == "emailfinder"
    assert result["rawOutputPath"].endswith("emailfinder_success.json")
    assert Path(result["rawOutputPath"]).exists()
    assert result["error"] is None


def test_fake_runner_returns_success_for_crosslinked_fixture():
    result, context = run_fixture_tool("crosslinked", "people.crosslinked")

    assert result["status"] == "SUCCESS"
    assert result["runId"] == context["runId"]
    assert result["nodeId"] == "people.crosslinked"
    assert result["toolName"] == "crosslinked"
    assert result["rawOutputPath"].endswith("crosslinked_success.json")
    assert Path(result["rawOutputPath"]).exists()
    assert result["error"] is None


def test_fake_runner_skips_when_required_input_missing():
    brv_registry = load_module("brv_registry")
    brv_runner = load_module("brv_runner")
    entry = brv_registry.load_registry_entry(REGISTRY / "website_builtin.yaml")
    node = {
        "nodeId": "website.discovery",
        "toolName": "website_builtin",
        "stage": "STAGE_1_BASE_DISCOVERY",
    }

    result = brv_runner.run_fake_tool(node, entry, {"fields": {}}, runs_dir=RUNS)

    assert result["status"] == "SKIPPED"
    assert result["nodeId"] == "website.discovery"
    assert result["toolName"] == "website_builtin"
    assert result["rawOutputPath"] is None
    assert result["error"]["code"] == "MISSING_INPUT"


def test_fake_runner_fails_when_fixture_missing_for_unknown_tool():
    brv_runner = load_module("brv_runner")
    node = {
        "nodeId": "unknown.tool",
        "toolName": "unknown_tool",
        "stage": "STAGE_TEST",
    }
    entry = {
        "toolName": "unknown_tool",
        "requires": [],
    }
    input_view = {
        "runId": "run_unknown",
        "fields": {},
    }

    result = brv_runner.run_fake_tool(node, entry, input_view, runs_dir=RUNS)

    assert result["status"] == "FAILED"
    assert result["toolName"] == "unknown_tool"
    assert result["rawOutputPath"] is None
    assert result["error"]["code"] == "FIXTURE_NOT_FOUND"
