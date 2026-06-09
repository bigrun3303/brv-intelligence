from __future__ import annotations


def _has_required_input(tool: dict, available_inputs: dict) -> tuple[bool, str | None]:
    input_types = tool.get("inputTypes", [])
    if tool.get("toolName") == "email_pattern_learner":
        if "official_email" in available_inputs or ("person_name" in available_inputs and "domain" in available_inputs):
            return True, None
        return False, "missing_input: official_email or person_name+domain"
    if tool.get("toolName") == "mx_check":
        if "email" in available_inputs:
            return True, None
        return False, "missing_input: email"
    for input_type in input_types:
        if input_type in available_inputs:
            return True, None
    required = input_types[0] if input_types else "input"
    return False, f"missing_input: {required}"


def match_tools(registry_entries: list[dict], event_type: str, available_inputs: dict) -> dict:
    tool_names: list[str] = []
    skipped: list[dict] = []
    for tool in registry_entries:
        if not tool.get("enabled", False):
            continue
        if event_type not in tool.get("triggers", []):
            continue
        ok, reason = _has_required_input(tool, available_inputs)
        if ok:
            tool_names.append(tool["toolName"])
        else:
            skipped.append({"toolName": tool["toolName"], "reason": reason})
    return {"toolNames": tool_names, "skipped": skipped}
