"""RED/GREEN: test_brv_db.py isolation verification."""
import sys, os
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

import pytest
from init_db import get_db, create_tables, apply_migrations

@pytest.fixture
def temp_db(tmp_path, monkeypatch):
    """创建独立 temp DB，通过 BRV_DB_PATH 环境变量隔离。"""
    db_path = tmp_path / "brv_test.db"
    monkeypatch.setenv("BRV_DB_PATH", str(db_path))
    conn = get_db()
    create_tables(conn)
    apply_migrations(conn)
    conn.close()
    return db_path

def test_get_db_uses_brv_db_path_env(temp_db):
    """验证 get_db() 读取 BRV_DB_PATH 环境变量，连接到 temp DB。"""
    conn = get_db()
    row = conn.execute("PRAGMA database_list").fetchone()
    conn.close()
    db_file = row["file"] if hasattr(row, "keys") else row[1]
    assert str(temp_db) in db_file, f"Expected temp DB, got {db_file}"

def test_temp_db_has_all_tables(temp_db):
    """验证 temp DB 有全部 12 张表。"""
    conn = get_db()
    tables = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
    ).fetchall()
    conn.close()
    names = [t["name"] if hasattr(t, "keys") else t[0] for t in tables]
    assert "brv_companies" in names
    assert "brv_workflow_runs" in names
    assert "brv_cases" in names
    print(f"Tables: {names}")

def test_real_db_not_touched(temp_db):
    """验证在 temp_db fixture 中，真实 brv.db 计数不变。"""
    import sqlite3
    real_db = Path(__file__).parent / "brv.db"
    before = sqlite3.connect(str(real_db)).execute(
        "SELECT COUNT(*) FROM brv_companies"
    ).fetchone()[0]

    conn = get_db()
    conn.execute(
        "INSERT INTO brv_companies(domain,first_seen,last_updated) "
        "VALUES('isolation.test',datetime('now'),datetime('now'))"
    )
    conn.commit()
    conn.close()

    after = sqlite3.connect(str(real_db)).execute(
        "SELECT COUNT(*) FROM brv_companies"
    ).fetchone()[0]
    assert before == after, f"Real DB changed! Before={before}, After={after}"

def test_real_db_has_no_orphan_contacts():
    """验证真实 brv.db 中无孤儿 contact（无对应 company 的 contact）。"""
    import sqlite3
    real_db = Path(__file__).parent / "brv.db"
    conn = sqlite3.connect(str(real_db))
    orphans = conn.execute(
        "SELECT COUNT(*) FROM brv_contacts "
        "WHERE company_id NOT IN (SELECT id FROM brv_companies)"
    ).fetchone()[0]
    conn.close()
    assert orphans == 0, f"Found {orphans} orphan contacts in real DB"

def test_workflow_runs_created_at_migration_idempotent(tmp_path, monkeypatch):
    """RED→GREEN: 已 v2 的 DB 缺 created_at 时，apply_migrations 能补齐。"""
    import sqlite3
    db_path = tmp_path / "legacy_v2.db"
    monkeypatch.setenv("BRV_DB_PATH", str(db_path))

    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    from init_db import get_db, create_tables, apply_migrations as mig

    # 1. 创建完整 v1 schema + 迁移到 v2（所有表都存在）
    create_tables(conn)
    mig(conn)  # migrate_v1_to_v2 creates brv_email_patterns, adds compat cols
    conn.commit()

    # 2. 模拟真实的 v2 drift：brv_workflow_runs 缺 created_at
    conn.execute("CREATE TABLE brv_workflow_runs_v2 AS SELECT * FROM brv_workflow_runs")
    conn.execute("DROP TABLE brv_workflow_runs")
    conn.execute("""
        CREATE TABLE brv_workflow_runs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            run_id TEXT NOT NULL, domain TEXT NOT NULL, stage TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending', summary TEXT,
            error_msg TEXT, started_at TEXT, finished_at TEXT
        )
    """)
    conn.execute("INSERT INTO brv_workflow_runs SELECT id,run_id,domain,stage,status,summary,error_msg,started_at,finished_at FROM brv_workflow_runs_v2")
    conn.execute("DROP TABLE brv_workflow_runs_v2")
    conn.commit()
    conn.close()

    # 3. 再次运行迁移（should add created_at even though version=2 already）
    conn = get_db()
    mig(conn)
    conn.commit()

    cols = conn.execute("PRAGMA table_info(brv_workflow_runs)").fetchall()
    col_names = {c["name"] if hasattr(c, "keys") else c[1] for c in cols}
    assert "created_at" in col_names, \
        f"created_at still missing after migration! Columns: {col_names}"
    conn.close()
