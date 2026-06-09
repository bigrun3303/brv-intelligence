from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SCHEMA_VERSION = "BRV0.1.0"
BASE = Path(__file__).resolve().parents[1]
FIXTURE_DIR = BASE / "samples" / "raw_outputs"


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _missing_input_result(node: dict, tool_name: str, input_view: dict, message: str) -> dict:
    timestamp = _now()
    return {
        "schemaVersion": SCHEMA_VERSION,
        "runId": input_view.get("runId"),
        "nodeId": node.get("nodeId"),
        "toolName": tool_name,
        "status": "SKIPPED",
        "startedAt": timestamp,
        "finishedAt": timestamp,
        "durationMs": 0,
        "rawOutputPath": None,
        "error": {
            "code": "MISSING_INPUT",
            "message": message,
        },
    }


def _success_result(node: dict, tool_name: str, input_view: dict, raw_output_path: Path) -> dict:
    started = _now()
    finished = _now()
    return {
        "schemaVersion": SCHEMA_VERSION,
        "runId": input_view.get("runId"),
        "nodeId": node.get("nodeId"),
        "toolName": tool_name,
        "status": "SUCCESS",
        "startedAt": started,
        "finishedAt": finished,
        "durationMs": 0,
        "rawOutputPath": str(raw_output_path),
        "error": None,
    }


def _fixture_path_for(tool_name: str) -> Path:
    return FIXTURE_DIR / f"{tool_name}_success.json"


def _required_paths(entry: dict) -> list[str]:
    paths = []
    for item in entry.get("requires", []):
        if isinstance(item, dict) and item.get("required") is True:
            paths.append(item.get("path", ""))
    return [p for p in paths if p]


def _required_field_present(input_view: dict, required_path: str) -> bool:
    # Phase 1 maps required context paths to ToolInputView fields by final segment.
    # company.website -> website, company.name -> companyName handled by registry field map.
    fields = input_view.get("fields", {}) if isinstance(input_view, dict) else {}
    final_segment = required_path.split(".")[-1]
    if final_segment == "name":
        candidate_keys = ["name", "companyName"]
    else:
        candidate_keys = [final_segment]
    return any(fields.get(key) not in (None, "") for key in candidate_keys)


def run_fake_tool(node: dict, entry: dict, input_view: dict, runs_dir: str | Path) -> dict:
    tool_name = entry.get("toolName") or node.get("toolName")

    for required_path in _required_paths(entry):
        if not _required_field_present(input_view, required_path):
            return _missing_input_result(
                node,
                tool_name,
                input_view,
                f"{tool_name} missing required input {required_path}",
            )

    raw_output_path = _fixture_path_for(tool_name)
    if not raw_output_path.exists():
        timestamp = _now()
        return {
            "schemaVersion": SCHEMA_VERSION,
            "runId": input_view.get("runId"),
            "nodeId": node.get("nodeId"),
            "toolName": tool_name,
            "status": "FAILED",
            "startedAt": timestamp,
            "finishedAt": timestamp,
            "durationMs": 0,
            "rawOutputPath": None,
            "error": {
                "code": "FIXTURE_NOT_FOUND",
                "message": str(raw_output_path),
            },
        }

    return _success_result(node, tool_name, input_view, raw_output_path)
