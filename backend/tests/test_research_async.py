"""Tests for asynchronous research trigger behavior."""
import sqlite3
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

BRV_BASE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(BRV_BASE / "backend"))
sys.path.insert(0, str(BRV_BASE / "data_base"))

import api
from api import app
from init_db import apply_migrations, create_tables


@pytest.fixture
def isolated_db(tmp_path, monkeypatch):
    db_path = tmp_path / "brv_test.db"
    monkeypatch.setenv("BRV_DB_PATH", str(db_path))
    conn = sqlite3.connect(db_path)
    create_tables(conn)
    apply_migrations(conn)
    conn.close()
    return db_path


@pytest.fixture
def client(isolated_db):
    return TestClient(app)


def test_research_returns_immediately_and_schedules_background_job(client, isolated_db, monkeypatch):
    scheduled = []

    def fake_start(run_id, domain):
        scheduled.append((run_id, domain))

    monkeypatch.setattr(api, "start_research_background", fake_start)

    response = client.post("/api/research", json={"domain": "example.com"})

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "accepted"
    assert body["run_id"]
    assert scheduled == [(body["run_id"], "example.com")]

    conn = sqlite3.connect(isolated_db)
    rows = conn.execute("SELECT run_id, domain, stage, status FROM brv_workflow_runs ORDER BY id").fetchall()
    conn.close()
    assert rows == [
        (body["run_id"], "example.com", "crawler", "queued"),
        (body["run_id"], "example.com", "harvester", "queued"),
        (body["run_id"], "example.com", "mx_check", "queued"),
        (body["run_id"], "example.com", "email_pattern", "queued"),
    ]


def test_update_run_stages_updates_only_specified_stage(tmp_path, monkeypatch):
    """RED→GREEN: _update_run_stages 只应更新指定 stage，不批量改全部。"""
    import sqlite3
    db_path = tmp_path / "test_bulk_update.db"
    monkeypatch.setenv("BRV_DB_PATH", str(db_path))

    conn = sqlite3.connect(str(db_path))
    from init_db import create_tables, apply_migrations
    create_tables(conn)
    apply_migrations(conn)

    run_id = "bulk-test-001"
    stages = ["crawler", "harvester", "mx_check", "email_pattern"]
    for stage in stages:
        conn.execute(
            "INSERT INTO brv_workflow_runs(run_id,domain,stage,status) "
            "VALUES(?,?,?,?)", (run_id, "test.com", stage, "queued")
        )
    conn.commit()
    conn.close()

    # 模拟只更新 crawler 阶段
    import api
    api._update_run_stages(run_id, "done", stage="crawler")

    # 验证只有 crawler 变 done，其余仍是 queued
    conn = sqlite3.connect(str(db_path))
    for stage in stages:
        row = conn.execute(
            "SELECT status FROM brv_workflow_runs WHERE run_id=? AND stage=?",
            (run_id, stage)
        ).fetchone()
        status = row[0]
        if stage == "crawler":
            assert status == "done", f"crawler should be done, got {status}"
        else:
            assert status == "queued", f"{stage} should still be queued, got {status}"
    conn.close()
