import importlib.util
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
DAG_FILE = BASE / "pipeline" / "realrunner-dag.yaml"
PHASE1_DAG = BASE / "pipeline" / "phase1-dag.yaml"

# Reuse the DAG parser from Phase 1 tests
sys_path_hack = str(BASE.parent / "phase-1" / "tests")
import sys
sys.path.insert(0, sys_path_hack)


def load_dag_module():
    spec = importlib.util.spec_from_file_location(
        "dag_tests",
        BASE.parent / "phase-1" / "tests" / "test_phase1_dag.py",
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


dag_mod = load_dag_module()


def test_realrunner_dag_file_exists():
    assert DAG_FILE.exists(), f"Missing DAG file: {DAG_FILE}"


def test_realrunner_dag_contains_key_nodes():
    dag = dag_mod.parse_simple_yaml(DAG_FILE)
    node_ids = {n["nodeId"] for n in dag.get("nodes", [])}
    required = [
        "harvester.domain_osint",
        "crawler.website_discovery",
        "email.pattern_learning",
        "contact.email_generation",
        "verification.mx_check",
        "verification.holehe",
        "resolution.merge_all",
        "scoring.final",
    ]
    missing = [n for n in required if n not in node_ids]
    assert not missing, f"Missing nodes: {missing}"


def test_realrunner_dag_has_no_cycles():
    dag = dag_mod.parse_simple_yaml(DAG_FILE)
    nodes = {n["nodeId"]: n for n in dag.get("nodes", [])}

    visiting = set()
    visited = set()

    def visit(node_id):
        assert node_id not in visiting, f"Cycle detected at {node_id}"
        if node_id in visited:
            return
        visiting.add(node_id)
        for dep in nodes[node_id].get("dependsOn", []):
            visit(dep)
        visiting.remove(node_id)
        visited.add(node_id)

    for node_id in nodes:
        visit(node_id)
    assert True


def test_realrunner_dag_dependencies_exist():
    dag = dag_mod.parse_simple_yaml(DAG_FILE)
    nodes = {n["nodeId"]: n for n in dag.get("nodes", [])}
    for node_id, node in nodes.items():
        for dep in node.get("dependsOn", []):
            assert dep in nodes, f"{node_id} depends on missing node {dep}"


def test_realrunner_dag_has_persistence_as_last_stage():
    dag = dag_mod.parse_simple_yaml(DAG_FILE)
    nodes = dag.get("nodes", [])
    persist = [n for n in nodes if "persistence" in n.get("nodeId", "")]
    assert len(persist) >= 1, "Missing persistence node"
    for p_node in persist:
        assert p_node["stage"] == "STAGE_9_PERSISTENCE"
