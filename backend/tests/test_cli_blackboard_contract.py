"""CLI-to-blackboard contract tests using an isolated DB."""
import importlib.util
import sqlite3
import sys
from pathlib import Path

BRV_BASE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(BRV_BASE / "data_base"))

from init_db import apply_migrations, create_tables


def load_cli_module():
    path = BRV_BASE / "phase-2" / "dashboard" / "cli_research.py"
    spec = importlib.util.spec_from_file_location("cli_research", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_cli_record_case_event_uses_isolated_db(tmp_path, monkeypatch):
    db_path = tmp_path / "brv_test.db"
    monkeypatch.setenv("BRV_DB_PATH", str(db_path))
    conn = sqlite3.connect(db_path)
    create_tables(conn)
    apply_migrations(conn)
    conn.close()

    cli = load_cli_module()
    case_id = cli.record_case_event(
        domain="example.com",
        tool_name="cli_research",
        evidence_type="CLI_RESEARCH_STARTED",
        snippet="fixture event",
    )

    conn = sqlite3.connect(db_path)
    cases = conn.execute("SELECT case_id, domain FROM brv_cases").fetchall()
    evidence = conn.execute(
        "SELECT case_id, tool_name, evidence_type, snippet FROM brv_blackboard_evidence"
    ).fetchall()
    conn.close()

    assert cases == [(case_id, "example.com")]
    assert evidence == [(case_id, "cli_research", "CLI_RESEARCH_STARTED", "fixture event")]
