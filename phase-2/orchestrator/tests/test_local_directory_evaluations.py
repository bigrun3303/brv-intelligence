"""Local directory evaluation queue contract tests."""
import json
from pathlib import Path

BASE = Path(__file__).resolve().parents[2]
EVAL_DIR = BASE / "evaluations" / "local-directories"


def test_local_directory_evaluation_queue_has_decisions():
    files = sorted(EVAL_DIR.glob("*/evaluation.json"))

    assert len(files) >= 3
    for path in files:
        data = json.loads(path.read_text(encoding="utf-8"))
        assert data["candidate"]
        assert data["region"] in {"middle_east", "central_asia", "southeast_asia", "australia", "africa", "latin_america"}
        assert data["decision"] in {"KEEP", "DEFER", "REJECT"}
        assert isinstance(data["command"], list)
        assert data["boundary"]
        assert data["reason"]


def test_keep_candidates_document_output_contract():
    keep_files = []
    for path in EVAL_DIR.glob("*/evaluation.json"):
        data = json.loads(path.read_text(encoding="utf-8"))
        if data["decision"] == "KEEP":
            keep_files.append(data)

    assert keep_files
    for data in keep_files:
        assert data["output_contract"] == ["company_name", "phone", "address", "website", "source_url", "captured_at"]
