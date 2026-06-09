from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
REGISTRY = BASE / "registry"

EXPECTED_FILES = {
    "website_builtin": REGISTRY / "website_builtin.yaml",
    "emailfinder": REGISTRY / "emailfinder.yaml",
    "crosslinked": REGISTRY / "crosslinked.yaml",
}

ALLOWED_CATEGORIES = {
    "WEBSITE_DISCOVERY",
    "DOMAIN_OSINT",
    "COMPANY_VERIFICATION",
    "PEOPLE_DISCOVERY",
    "EMAIL_DISCOVERY",
    "PHONE_DISCOVERY",
    "EMAIL_VERIFICATION",
    "PHONE_VERIFICATION",
    "COMPANY_RESEARCH",
    "TARGET_FIT_ANALYSIS",
    "INTERNAL_SCORING",
    "ENTITY_RESOLUTION",
    "PERSISTENCE",
}

ALLOWED_PRODUCES = {
    "COMPANY_CANDIDATE",
    "PERSON_CANDIDATE",
    "EMAIL_CONTACT_CANDIDATE",
    "PHONE_CONTACT_CANDIDATE",
    "SOCIAL_CONTACT_CANDIDATE",
    "EMAIL_PATTERN",
    "VERIFICATION_SIGNAL",
    "EVIDENCE",
    "RESEARCH_SUMMARY",
    "TARGET_FIT_SIGNAL",
}


def parse_simple_yaml(path: Path) -> dict:
    """Tiny YAML reader for BRV registry fixtures.

    Supports the subset we expect in Task C:
    - top-level scalar keys
    - nested dict blocks via indentation
    - list blocks via '- value' or '- key: value'

    This avoids requiring PyYAML during the contract phase.
    """
    if not path.exists():
        raise FileNotFoundError(f"missing registry file: {path}")

    root: dict = {}
    stack: list[tuple[int, object]] = [(-1, root)]

    def coerce(value: str):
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

    for raw in path.read_text(encoding="utf-8").splitlines():
        if not raw.strip() or raw.strip().startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        line = raw.strip()
        while stack and indent <= stack[-1][0]:
            stack.pop()
        parent = stack[-1][1]

        if line.startswith("- "):
            assert isinstance(parent, list), f"list item without list parent in {path}: {line}"
            item = line[2:]
            if ":" in item:
                key, value = item.split(":", 1)
                obj = {key.strip(): coerce(value)} if value.strip() else {key.strip(): {}}
                parent.append(obj)
                if not value.strip():
                    stack.append((indent, obj[key.strip()]))
                else:
                    stack.append((indent, obj))
            else:
                parent.append(coerce(item))
            continue

        key, value = line.split(":", 1)
        key = key.strip()
        value = value.strip()
        if value:
            assert isinstance(parent, dict)
            parent[key] = coerce(value)
        else:
            assert isinstance(parent, dict)
            # BRV registry files use these keys as list containers.
            if key in {"requires", "produces", "argvTemplate", "fallbackPaths"}:
                container = []
            else:
                container = {}
            parent[key] = container
            stack.append((indent, container))
    return root


def require_fields(entry: dict, fields: list[str]) -> None:
    missing = [field for field in fields if field not in entry]
    assert not missing, f"missing required registry fields: {missing}"


def get_registry(tool_name: str) -> dict:
    return parse_simple_yaml(EXPECTED_FILES[tool_name])


def test_phase1_registry_files_exist():
    for path in EXPECTED_FILES.values():
        assert path.exists(), f"missing registry file: {path}"


def test_website_builtin_registry_contract():
    entry = get_registry("website_builtin")
    require_fields(entry, ["schemaVersion", "toolName", "displayName", "enabled", "category", "runner", "requires", "produces", "constraints", "runtime"])
    assert entry["schemaVersion"] == "BRV0.1.0"
    assert entry["toolName"] == "website_builtin"
    assert entry["category"] == "WEBSITE_DISCOVERY"
    assert entry["category"] in ALLOWED_CATEGORIES
    assert "COMPANY_CANDIDATE" in entry["produces"]
    assert "EMAIL_CONTACT_CANDIDATE" in entry["produces"]
    assert "PHONE_CONTACT_CANDIDATE" in entry["produces"]
    assert "EVIDENCE" in entry["produces"]
    assert entry["constraints"]["requiresLogin"] is False
    assert entry["constraints"]["requiresPaidApi"] is False
    assert entry["constraints"]["usesStealth"] is False


def test_emailfinder_registry_contract():
    entry = get_registry("emailfinder")
    require_fields(entry, ["schemaVersion", "toolName", "displayName", "enabled", "category", "runner", "requires", "produces", "constraints", "runtime"])
    assert entry["schemaVersion"] == "BRV0.1.0"
    assert entry["toolName"] == "emailfinder"
    assert entry["category"] == "EMAIL_DISCOVERY"
    assert entry["category"] in ALLOWED_CATEGORIES
    assert "EMAIL_CONTACT_CANDIDATE" in entry["produces"]
    assert "EMAIL_PATTERN" in entry["produces"]
    assert "EVIDENCE" in entry["produces"]
    assert entry["constraints"]["requiresLogin"] is False
    assert entry["constraints"]["requiresPaidApi"] is False
    assert entry["constraints"]["usesStealth"] is False


def test_crosslinked_registry_contract():
    entry = get_registry("crosslinked")
    require_fields(entry, ["schemaVersion", "toolName", "displayName", "enabled", "category", "runner", "requires", "produces", "constraints", "runtime"])
    assert entry["schemaVersion"] == "BRV0.1.0"
    assert entry["toolName"] == "crosslinked"
    assert entry["category"] == "PEOPLE_DISCOVERY"
    assert entry["category"] in ALLOWED_CATEGORIES
    assert "PERSON_CANDIDATE" in entry["produces"]
    assert "EMAIL_PATTERN" in entry["produces"]
    assert "EVIDENCE" in entry["produces"]
    assert entry["constraints"]["requiresLogin"] is False
    assert entry["constraints"]["requiresPaidApi"] is False
    assert entry["constraints"]["usesStealth"] is False
    assert entry["constraints"]["parallelSafe"] is False
    assert entry["constraints"]["maxConcurrency"] == 1


def test_phase1_registry_produces_only_allowed_values():
    for tool_name in EXPECTED_FILES:
        entry = get_registry(tool_name)
        invalid = [item for item in entry["produces"] if item not in ALLOWED_PRODUCES]
        assert not invalid, f"{tool_name} has invalid produces values: {invalid}"
