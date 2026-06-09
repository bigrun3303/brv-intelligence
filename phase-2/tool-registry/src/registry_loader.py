from __future__ import annotations

import json
from pathlib import Path

MODE_BUDGETS = {
    "quick": {"maxRounds": 1, "maxToolRuns": 3, "maxRuntimeSeconds": 60},
    "standard": {"maxRounds": 3, "maxToolRuns": 8, "maxRuntimeSeconds": 180},
    "deep": {"maxRounds": 5, "maxToolRuns": 15, "maxRuntimeSeconds": 420},
}


def load_registry(path: str | Path) -> list[dict]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return data["tools"]


def load_mode_budget(mode: str) -> dict:
    try:
        return dict(MODE_BUDGETS[mode])
    except KeyError as exc:
        raise ValueError(f"unknown mode: {mode}") from exc
