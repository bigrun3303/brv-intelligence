from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
PIPELINE = BASE / "pipeline"
REGISTRY = BASE / "registry"
DAG_FILE = PIPELINE / "phase1-dag.yaml"

EXPECTED_NODES = [
    "context.prepare",
    "context.normalize_company",
    "website.discovery",
    "email.discovery_emailfinder",
    "people.crosslinked",
    "contact.email_pattern_generation",
    "resolution.merge_candidates",
    "scoring.company_person_contact_scores",
    "persistence.write_candidates",
    "persistence.write_final_results",
]

STAGE_ORDER = {
    "STAGE_0_CONTEXT_PREPARE": 0,
    "STAGE_1_BASE_DISCOVERY": 1,
    "STAGE_2_CONTEXT_AGGREGATION": 2,
    "STAGE_3_COMPANY_RESEARCH": 3,
    "STAGE_4_PEOPLE_DISCOVERY": 4,
    "STAGE_5_CONTACT_DISCOVERY": 5,
    "STAGE_6_VERIFICATION": 6,
    "STAGE_7_ENTITY_RESOLUTION": 7,
    "STAGE_8_SCORING": 8,
    "STAGE_9_PERSISTENCE": 9,
}

FORBIDDEN_PHASE1_TOOLS = {
    "holehe",
    "phoneinfoga",
    "google_maps_scraper",
    "ai_find_customer_logic",
    "ai_company_researcher_logic",
}


def parse_simple_yaml(path: Path):
    """Tiny YAML reader for Phase 1 DAG fixtures.

    Supports the BRV subset:
    - top-level `nodes:` list
    - each node is a dict item
    - simple scalar keys
    - simple list keys: dependsOn/requires/consumes/produces
    """
    if not path.exists():
        raise FileNotFoundError(f"missing DAG file: {path}")

    root = {}
    stack: list[tuple[int, object]] = [(-1, root)]
    list_keys = {"nodes", "dependsOn", "requires", "consumes", "produces"}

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
            assert isinstance(parent, list), f"list item without list parent: {line}"
            item = line[2:]
            if ":" in item:
                key, value = item.split(":", 1)
                obj = {key.strip(): coerce(value)} if value.strip() else {key.strip(): {}}
                parent.append(obj)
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
            container = [] if key in list_keys else {}
            parent[key] = container
            stack.append((indent, container))
    return root


def load_dag():
    return parse_simple_yaml(DAG_FILE)


def nodes_by_id():
    dag = load_dag()
    nodes = dag.get("nodes", [])
    return {node["nodeId"]: node for node in nodes}


def test_phase1_dag_file_exists():
    assert DAG_FILE.exists(), f"missing DAG file: {DAG_FILE}"


def test_phase1_dag_contains_expected_nodes():
    nodes = nodes_by_id()
    missing = [node_id for node_id in EXPECTED_NODES if node_id not in nodes]
    assert not missing, f"missing Phase 1 DAG nodes: {missing}"


def test_phase1_dag_node_ids_are_unique():
    dag = load_dag()
    node_ids = [node["nodeId"] for node in dag.get("nodes", [])]
    assert len(node_ids) == len(set(node_ids)), "nodeId values must be unique"


def test_phase1_dag_dependencies_exist():
    nodes = nodes_by_id()
    for node in nodes.values():
        for dep in node.get("dependsOn", []):
            assert dep in nodes, f"{node['nodeId']} depends on missing node {dep}"


def test_phase1_dag_has_no_cycles():
    nodes = nodes_by_id()
    visiting = set()
    visited = set()

    def visit(node_id: str):
        assert node_id not in visiting, f"cycle detected at {node_id}"
        if node_id in visited:
            return
        visiting.add(node_id)
        for dep in nodes[node_id].get("dependsOn", []):
            visit(dep)
        visiting.remove(node_id)
        visited.add(node_id)

    for node_id in nodes:
        visit(node_id)


def test_phase1_dag_stage_order_does_not_go_backwards():
    nodes = nodes_by_id()
    for node in nodes.values():
        node_stage = STAGE_ORDER[node["stage"]]
        for dep in node.get("dependsOn", []):
            dep_stage = STAGE_ORDER[nodes[dep]["stage"]]
            assert dep_stage <= node_stage, f"{node['nodeId']} depends on later-stage node {dep}"


def test_phase1_dag_tool_names_are_registered_or_internal():
    nodes = nodes_by_id()
    registered_tools = {path.stem for path in REGISTRY.glob("*.yaml")}
    for node in nodes.values():
        tool_name = node["toolName"]
        if tool_name.startswith("internal_"):
            continue
        assert tool_name in registered_tools, f"toolName {tool_name} is not registered"


def test_phase1_dag_does_not_include_forbidden_phase1_tools():
    nodes = nodes_by_id()
    used_tools = {node["toolName"] for node in nodes.values()}
    forbidden = sorted(used_tools & FORBIDDEN_PHASE1_TOOLS)
    assert not forbidden, f"Phase 1 DAG must not include forbidden tools: {forbidden}"
