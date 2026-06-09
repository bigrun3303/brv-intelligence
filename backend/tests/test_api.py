"""FastAPI integration tests using an isolated SQLite database."""
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

BRV_BASE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(BRV_BASE / "backend"))
sys.path.insert(0, str(BRV_BASE / "data_base"))

from api import app
from init_db import apply_migrations, create_tables, now


@pytest.fixture
def isolated_db(tmp_path, monkeypatch):
    db_path = tmp_path / "brv_test.db"
    monkeypatch.setenv("BRV_DB_PATH", str(db_path))
    import sqlite3

    conn = sqlite3.connect(db_path)
    create_tables(conn)
    apply_migrations(conn)
    conn.close()
    return db_path


@pytest.fixture
def client(isolated_db):
    return TestClient(app)


def insert_company(db_path, domain="example.com", name="Example"):
    import sqlite3

    conn = sqlite3.connect(db_path)
    cursor = conn.execute(
        """INSERT INTO brv_companies
        (domain, name, website, status, first_seen, last_updated)
        VALUES (?, ?, ?, ?, ?, ?)""",
        (domain, name, f"https://{domain}", "pending", now(), now()),
    )
    conn.commit()
    company_id = cursor.lastrowid
    conn.close()
    return company_id


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_api_health_reports_schema_valid(client, isolated_db):
    r = client.get("/api/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert body["version"] == "brv-api-1.1"
    assert body["db"]["connected"] is True
    assert body["db"]["schemaValid"] is True
    assert body["db"]["missingTables"] == []
    assert body["db"]["path"] == str(isolated_db)


def test_api_health_reports_degraded_schema(tmp_path, monkeypatch):
    db_path = tmp_path / "missing_schema.db"
    monkeypatch.setenv("BRV_DB_PATH", str(db_path))
    import sqlite3

    conn = sqlite3.connect(db_path)
    conn.execute("CREATE TABLE schema_version (version INTEGER PRIMARY KEY, applied_at TEXT NOT NULL, description TEXT)")
    conn.close()
    with TestClient(app) as local_client:
        r = local_client.get("/api/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "degraded"
    assert body["db"]["connected"] is True
    assert body["db"]["schemaValid"] is False
    assert "brv_workflow_runs" in body["db"]["missingTables"]


def test_list_companies_uses_isolated_db(client, isolated_db):
    cid = insert_company(isolated_db, domain="isolated-db-only.test", name="Isolated Only")
    r = client.get("/api/companies")
    assert r.status_code == 200
    assert r.json() == [
        {
            "id": cid,
            "domain": "isolated-db-only.test",
            "name": "Isolated Only",
            "website": "https://isolated-db-only.test",
            "country": None,
            "description": None,
            "status": "pending",
        }
    ]


def test_get_company_not_found(client):
    r = client.get("/api/companies/99999")
    assert r.status_code == 404


def test_update_company_status(client, isolated_db):
    cid = insert_company(isolated_db)
    r = client.put(f"/api/companies/{cid}", json={"status": "contacted"})
    assert r.status_code == 200
    assert r.json()["status"] == "contacted"


def test_delete_company(client, isolated_db):
    cid = insert_company(isolated_db)
    r = client.delete(f"/api/companies/{cid}")
    assert r.status_code == 200
    assert r.json() == {"deleted": cid}


# ── Column-level schema health (Phase B) ──

def test_api_health_detects_missing_columns(tmp_path, monkeypatch):
    """RED→GREEN: /api/health 能发现 brv_workflow_runs 缺 created_at 列。"""
    import sqlite3
    db_path = tmp_path / "drift_test.db"
    monkeypatch.setenv("BRV_DB_PATH", str(db_path))

    # 创建含 created_at 的完整 schema
    conn = sqlite3.connect(str(db_path))
    from init_db import create_tables, apply_migrations
    create_tables(conn)
    apply_migrations(conn)
    conn.commit()

    # 故意删除 created_at 列，模拟 legacy v2 DB 漂移
    conn.execute(
        "CREATE TABLE brv_workflow_runs_v2 AS SELECT * FROM brv_workflow_runs"
    )
    conn.execute("DROP TABLE brv_workflow_runs")
    conn.execute("""
        CREATE TABLE brv_workflow_runs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            run_id TEXT NOT NULL, domain TEXT NOT NULL, stage TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending',
            summary TEXT, error_msg TEXT, started_at TEXT, finished_at TEXT
        )
    """)
    conn.execute(
        "INSERT INTO brv_workflow_runs SELECT "
        "id,run_id,domain,stage,status,summary,error_msg,started_at,finished_at "
        "FROM brv_workflow_runs_v2"
    )
    conn.execute("DROP TABLE brv_workflow_runs_v2")
    conn.commit()
    conn.close()

    from fastapi.testclient import TestClient
    from api import app
    with TestClient(app) as c:
        r = c.get("/api/health")
    assert r.status_code == 200
    body = r.json()
    assert body["db"]["schemaValid"] is False, \
        f"Expected schemaValid=False for missing created_at, got {body}"
    assert "missingColumns" in body["db"], \
        "Expected missingColumns in response"
    missing = body["db"]["missingColumns"]
    assert "brv_workflow_runs" in missing, \
        f"Expected brv_workflow_runs in missingColumns, got {list(missing.keys())}"
    assert "created_at" in missing["brv_workflow_runs"], \
        f"Expected created_at missing, got {missing['brv_workflow_runs']}"
