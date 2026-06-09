"""Region-aware orchestration plan tests."""
import importlib.util
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
SRC = BASE / "src"


def load_module(module_name: str):
    path = SRC / f"{module_name}.py"
    spec = importlib.util.spec_from_file_location(module_name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_middle_east_region_prioritizes_relevant_sources():
    module = load_module("region_orchestrator")

    plan = module.build_region_plan("middle_east")

    assert plan["region"] == "middle_east"
    assert plan["languages"] == ["en", "ar"]
    assert plan["sourcePriority"][:4] == [
        "website_team_news",
        "linkedin_manual_import",
        "local_directory",
        "yellowpages",
    ]
    assert "مشتريات" in plan["roleKeywords"]


def test_latin_america_region_uses_local_directories_before_harvester():
    module = load_module("region_orchestrator")

    plan = module.build_region_plan("latin_america")

    assert plan["languages"] == ["es", "pt", "en"]
    assert plan["sourcePriority"].index("local_directory") < plan["sourcePriority"].index("theharvester")
    assert plan["sourcePriority"].index("yellowpages") < plan["sourcePriority"].index("theharvester")
    assert "comprador internacional" in plan["roleKeywords"]


def test_unknown_region_falls_back_to_default_priority():
    module = load_module("region_orchestrator")

    plan = module.build_region_plan("unknown")

    assert plan["region"] == "unknown"
    assert plan["languages"] == ["en"]
    assert plan["sourcePriority"] == module.DEFAULT_SOURCE_PRIORITY
    assert plan["roleKeywords"] == []
