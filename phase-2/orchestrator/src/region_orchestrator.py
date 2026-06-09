from __future__ import annotations

import json
from pathlib import Path

DEFAULT_SOURCE_PRIORITY = [
    "website_team_news",
    "linkedin_manual_import",
    "theharvester",
    "holehe",
]


def _config_path() -> Path:
    return Path(__file__).resolve().parents[3] / "config" / "region_profiles.json"


def load_region_profiles() -> dict:
    path = _config_path()
    if not path.exists():
        return {"regions": {}}
    return json.loads(path.read_text(encoding="utf-8"))


def build_region_plan(region: str | None) -> dict:
    normalized_region = (region or "").strip().lower()
    profile = load_region_profiles().get("regions", {}).get(normalized_region, {})
    return {
        "region": normalized_region or "default",
        "languages": profile.get("languages", ["en"]),
        "sourcePriority": profile.get("source_priority", DEFAULT_SOURCE_PRIORITY),
        "roleKeywords": profile.get("role_keywords", []),
    }
