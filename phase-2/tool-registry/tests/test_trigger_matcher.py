"""Trigger matching tests for tool registry events."""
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


def registry_entries():
    loader = load_module("registry_loader")
    return loader.load_registry(BASE / "tool_registry.json")


def test_official_email_found_triggers_pattern_learner():
    matcher = load_module("trigger_matcher")
    result = matcher.match_tools(
        registry_entries(),
        event_type="official_email_found",
        available_inputs={"official_email": "sales@example.com", "domain": "example.com"},
    )
    assert result["toolNames"] == ["email_pattern_learner"]
    assert result["skipped"] == []


def test_email_candidate_generated_triggers_mx_and_holehe():
    matcher = load_module("trigger_matcher")
    result = matcher.match_tools(
        registry_entries(),
        event_type="email_candidate_generated",
        available_inputs={"email": "david.brown@example.com", "domain": "example.com"},
    )
    assert result["toolNames"] == ["mx_check", "holehe"]
    assert result["skipped"] == []


def test_missing_input_returns_skip_reason():
    matcher = load_module("trigger_matcher")
    result = matcher.match_tools(
        registry_entries(),
        event_type="email_candidate_generated",
        available_inputs={"domain": "example.com"},
    )
    assert result["toolNames"] == []
    assert result["skipped"] == [
        {"toolName": "mx_check", "reason": "missing_input: email"},
        {"toolName": "holehe", "reason": "missing_input: email"},
    ]
