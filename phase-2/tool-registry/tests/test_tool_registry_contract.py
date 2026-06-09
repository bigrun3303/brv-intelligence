"""Tool Registry contract tests."""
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


def test_registry_entries_have_required_fields():
    loader = load_module("registry_loader")
    entries = loader.load_registry(BASE / "tool_registry.json")
    assert {entry["toolName"] for entry in entries} == {
        "website_crawler",
        "theharvester",
        "mx_check",
        "holehe",
        "phone_validator",
        "phoneinfoga",
        "email_pattern_learner",
    }
    required = {
        "toolName",
        "enabled",
        "inputTypes",
        "outputTypes",
        "triggers",
        "modes",
        "budget",
        "requiresLogin",
        "requiresPaidApi",
    }
    for entry in entries:
        assert required.issubset(entry.keys())
        assert entry["requiresLogin"] is False
        assert entry["requiresPaidApi"] is False
        assert isinstance(entry["inputTypes"], list)
        assert isinstance(entry["outputTypes"], list)
        assert isinstance(entry["triggers"], list)


def test_load_mode_budget():
    loader = load_module("registry_loader")
    assert loader.load_mode_budget("quick") == {
        "maxRounds": 1,
        "maxToolRuns": 3,
        "maxRuntimeSeconds": 60,
    }
    assert loader.load_mode_budget("standard") == {
        "maxRounds": 3,
        "maxToolRuns": 8,
        "maxRuntimeSeconds": 180,
    }
    assert loader.load_mode_budget("deep") == {
        "maxRounds": 5,
        "maxToolRuns": 15,
        "maxRuntimeSeconds": 420,
    }
    try:
        loader.load_mode_budget("unknown")
    except ValueError:
        pass
    else:
        raise AssertionError("unknown mode should raise ValueError")
