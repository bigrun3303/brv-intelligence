from __future__ import annotations

import json
from pathlib import Path


def write_phase1_results(run_id: str, resolved: dict, scores: dict, output_dir: Path | str) -> Path:
    base = Path(output_dir)
    run_dir = base / run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    output_path = run_dir / "phase1_results.json"

    payload = {
        "schemaVersion": "BRV0.1.0",
        "runId": run_id,
        "resolved": {
            "companies": resolved.get("companies", []),
            "people": resolved.get("people", []),
            "contacts": resolved.get("contacts", []),
        },
        "scores": {
            "companies": scores.get("companies", []),
            "people": scores.get("people", []),
            "contacts": scores.get("contacts", []),
        },
    }
    output_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return output_path
