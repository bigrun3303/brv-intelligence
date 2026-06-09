import importlib.util
import json
import tempfile
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
SRC = BASE / "src"


def load_module(module_name: str):
    path = SRC / f"{module_name}.py"
    if not path.exists():
        raise FileNotFoundError(f"missing module: {path}")
    spec = importlib.util.spec_from_file_location(module_name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def minimal_lead():
    return {
        "leadId": 101,
        "companyName": "ABC Building Materials LLC",
        "website": "https://abcsteel.com",
        "country": "UAE",
        "productContext": "GI Coil / Rebar",
    }


def test_phase1_fixture_pipeline_writes_complete_result_json():
    brv_pipeline = load_module("brv_pipeline")
    brv_context = load_module("brv_context")
    context = brv_context.create_company_research_context(minimal_lead())

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        result = brv_pipeline.run_phase1_fixture_pipeline(context, output_dir=tmp_path)

        assert result["status"] == "COMPLETED"
        assert result["runId"] == context["runId"]
        assert result["outputPath"] == tmp_path / context["runId"] / "phase1_results.json"
        assert result["outputPath"].exists()

        data = json.loads(result["outputPath"].read_text(encoding="utf-8"))
        assert data["schemaVersion"] == "BRV0.1.0"
        assert data["runId"] == context["runId"]
        assert len(data["resolved"]["companies"]) == 1
        assert len(data["resolved"]["people"]) == 2
        assert len(data["resolved"]["contacts"]) >= 2
        assert data["scores"]["companies"][0]["score"] == 60
        assert data["scores"]["people"]
        assert data["scores"]["contacts"]


def test_phase1_fixture_pipeline_uses_only_fixture_sources():
    brv_pipeline = load_module("brv_pipeline")
    brv_context = load_module("brv_context")
    context = brv_context.create_company_research_context(minimal_lead())

    with tempfile.TemporaryDirectory() as tmp:
        result = brv_pipeline.run_phase1_fixture_pipeline(context, output_dir=Path(tmp))

        assert result["mode"] == "PHASE1_FIXTURE"
        assert result["toolRuns"] == [
            "website_builtin",
            "emailfinder",
            "crosslinked",
        ]
        assert result["realToolsCalled"] is False
        assert result["leadsDbWritten"] is False
