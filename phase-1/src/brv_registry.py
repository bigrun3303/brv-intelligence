from __future__ import annotations

from pathlib import Path
from typing import Any

LIST_KEYS = {"requires", "produces", "argvTemplate", "fallbackPaths"}


def _coerce(value: str) -> Any:
    value = value.strip()
    if value == "true":
        return True
    if value == "false":
        return False
    if value == "null":
        return None
    try:
        return int(value)
    except ValueError:
        return value.strip('"')


def _parse_simple_yaml(path: Path) -> dict:
    if not path.exists():
        raise FileNotFoundError(f"missing registry entry: {path}")

    root: dict[str, Any] = {}
    stack: list[tuple[int, Any]] = [(-1, root)]

    for raw in path.read_text(encoding="utf-8").splitlines():
        if not raw.strip() or raw.strip().startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        line = raw.strip()
        while stack and indent <= stack[-1][0]:
            stack.pop()
        parent = stack[-1][1]

        if line.startswith("- "):
            if not isinstance(parent, list):
                raise ValueError(f"list item without list parent: {path}: {line}")
            item = line[2:]
            if ":" in item:
                key, value = item.split(":", 1)
                obj = {key.strip(): _coerce(value)} if value.strip() else {key.strip(): {}}
                parent.append(obj)
                stack.append((indent, obj))
            else:
                parent.append(_coerce(item))
            continue

        key, value = line.split(":", 1)
        key = key.strip()
        value = value.strip()
        if value:
            if not isinstance(parent, dict):
                raise ValueError(f"mapping item without mapping parent: {path}: {line}")
            parent[key] = _coerce(value)
        else:
            if not isinstance(parent, dict):
                raise ValueError(f"mapping item without mapping parent: {path}: {line}")
            container: Any = [] if key in LIST_KEYS else {}
            parent[key] = container
            stack.append((indent, container))
    return root


def load_registry_entry(path: str | Path) -> dict:
    return _parse_simple_yaml(Path(path))


def _get_path(context: dict, dotted_path: str) -> Any:
    current: Any = context
    for part in dotted_path.split("."):
        if not isinstance(current, dict) or part not in current:
            return None
        current = current[part]
    return current


def _required_paths(entry: dict) -> list[str]:
    required = []
    for item in entry.get("requires", []):
        if isinstance(item, dict) and item.get("required") is True:
            required.append(item.get("path", ""))
    return [path for path in required if path]


def _validate_required_inputs(context: dict, entry: dict) -> None:
    for path in _required_paths(entry):
        value = _get_path(context, path)
        if value is None or value == "":
            raise ValueError(f"MISSING_INPUT: {entry.get('toolName')} requires {path}")


def build_tool_input_view(context: dict, entry: dict) -> dict:
    _validate_required_inputs(context, entry)
    tool_name = entry["toolName"]
    view_name = entry.get("inputView", {}).get("viewName") or f"{tool_name}InputView"
    configured_fields = entry.get("inputView", {}).get("fields", {})

    fields = {}
    for output_name, context_path in configured_fields.items():
        fields[output_name] = _get_path(context, context_path)

    return {
        "schemaVersion": context.get("schemaVersion", "BRV0.1.0"),
        "viewName": view_name,
        "toolName": tool_name,
        "contextId": context.get("contextId"),
        "runId": context.get("runId"),
        "fields": fields,
    }
