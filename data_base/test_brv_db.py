"""
BRV Database Integration Tests
Tests insert, query, update, delete operations across all 7 tables.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pytest
from init_db import get_db, now, DB_PATH, create_tables, apply_migrations


@pytest.fixture
def temp_db(tmp_path, monkeypatch):
    """每次测试使用独立 temp DB，通过 BRV_DB_PATH 环境变量隔离。"""
    db_path = tmp_path / "brv_test.db"
    monkeypatch.setenv("BRV_DB_PATH", str(db_path))
    conn = get_db()
    create_tables(conn)
    apply_migrations(conn)
    conn.close()
    return db_path


def _table_names(conn):
    return {
        row[0]
        for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
    }


def test_create_tables_includes_workflow_runs(tmp_path):
    conn = _sqlite3.connect(tmp_path / "brv_test.db")
    create_tables(conn)
    assert "brv_workflow_runs" in _table_names(conn)
    conn.close()


def test_create_tables_includes_blackboard_tables(tmp_path):
    conn = _sqlite3.connect(tmp_path / "brv_test.db")
    create_tables(conn)
    tables = _table_names(conn)
    assert "brv_cases" in tables
    assert "brv_entity_candidates" in tables
    assert "brv_blackboard_evidence" in tables
    conn.close()


def test_entity_candidate_status_is_constrained(tmp_path):
    conn = _sqlite3.connect(tmp_path / "brv_test.db")
    create_tables(conn)
    timestamp = now()
    conn.execute(
        """INSERT INTO brv_cases
        (case_id, domain, company_name, status, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?)""",
        ("case_test", "example.com", "Example", "open", timestamp, timestamp),
    )
    try:
        conn.execute(
            """INSERT INTO brv_entity_candidates
            (case_id, candidate_id, entity_type, display_name, source_type, status, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            ("case_test", "cand_bad", "PERSON", "Bad Candidate", "AUTOMATED", "not_a_status", timestamp, timestamp),
        )
    except _sqlite3.IntegrityError:
        pass
    else:
        raise AssertionError("invalid candidate status should be rejected")

    try:
        conn.execute(
            """INSERT INTO brv_entity_candidates
            (case_id, candidate_id, entity_type, display_name, source_type, status, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            ("case_test", "cand_bad_source", "PERSON", "Bad Source", "ROBOT", "candidate", timestamp, timestamp),
        )
    except _sqlite3.IntegrityError:
        pass
    else:
        raise AssertionError("invalid source type should be rejected")
    conn.close()


def test_verify_tables_includes_live_api_tables(tmp_path):
    from init_db import verify_tables

    conn = _sqlite3.connect(tmp_path / "brv_test.db")
    create_tables(conn)
    apply_migrations(conn)
    assert verify_tables(conn) is True
    conn.close()


def test_get_missing_tables_reports_workflow_runs_when_absent(tmp_path):
    from init_db import get_missing_tables

    conn = _sqlite3.connect(tmp_path / "brv_test.db")
    create_tables(conn)
    apply_migrations(conn)
    conn.execute("DROP TABLE brv_workflow_runs")
    assert get_missing_tables(conn) == ["brv_workflow_runs"]
    conn.close()


def test_create_and_insert_company(temp_db):
    from init_db import get_db
    conn = get_db()
    conn.execute(
        """INSERT INTO brv_companies
        (domain, name, website, country, description, status, first_seen, last_updated)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        ("test-company.com", "Test Company LLC", "https://test-company.com",
         "UAE", "A test company for testing", "pending", now(), now()),
    )
    conn.commit()
    row = conn.execute("SELECT * FROM brv_companies WHERE domain=?",
                       ("test-company.com",)).fetchone()
    assert row is not None
    assert row["name"] == "Test Company LLC"
    assert row["domain"] == "test-company.com"
    conn.close()


def test_insert_contacts(temp_db):
    from init_db import get_db
    conn = get_db()
    conn.execute(
        """INSERT INTO brv_companies
        (domain, name, website, status, first_seen, last_updated)
        VALUES (?, ?, ?, ?, ?, ?)""",
        ("contact-test.com", "ContactCo", "https://contact-test.com",
         "pending", now(), now()),
    )
    conn.commit()
    company = conn.execute(
        "SELECT id FROM brv_companies WHERE domain=?", ("contact-test.com",)
    ).fetchone()
    assert company is not None

    conn.execute(
        "INSERT INTO brv_contacts (company_id, type, value, subtype, source, created_at) VALUES (?,?,?,?,?,?)",
        (company["id"], "email", "test@contact-test.com", "generic", "website_crawler", now()),
    )
    conn.execute(
        "INSERT INTO brv_contacts (company_id, type, value, subtype, source, created_at) VALUES (?,?,?,?,?,?)",
        (company["id"], "phone", "+971 4 123 4567", "landline", "website_crawler", now()),
    )
    conn.commit()

    contacts = conn.execute(
        "SELECT * FROM brv_contacts WHERE company_id=?", (company["id"],)
    ).fetchall()
    assert len(contacts) == 2
    assert contacts[0]["type"] == "email"
    assert contacts[1]["type"] == "phone"
    conn.close()


def test_insert_people(temp_db):
    from init_db import get_db
    conn = get_db()
    conn.execute(
        """INSERT INTO brv_companies
        (domain, name, website, status, first_seen, last_updated)
        VALUES (?, ?, ?, ?, ?, ?)""",
        ("people-test.com", "PeopleCo", "https://people-test.com",
         "pending", now(), now()),
    )
    conn.commit()
    company = conn.execute(
        "SELECT id FROM brv_companies WHERE domain=?", ("people-test.com",)
    ).fetchone()

    conn.execute(
        "INSERT INTO brv_people (company_id, name, title, linkedin_url, source, confidence, created_at) VALUES (?,?,?,?,?,?,?)",
        (company["id"], "John Doe", "Procurement Manager",
         "https://linkedin.com/in/johndoe", "linkedin_import", 0.78, now()),
    )
    conn.commit()

    person = conn.execute(
        "SELECT * FROM brv_people WHERE linkedin_url=?",
        ("https://linkedin.com/in/johndoe",),
    ).fetchone()
    assert person is not None
    assert person["name"] == "John Doe"
    assert person["title"] == "Procurement Manager"
    conn.close()


def test_insert_evidence(temp_db):
    from init_db import get_db
    conn = get_db()
    conn.execute(
        """INSERT INTO brv_companies
        (domain, name, website, status, first_seen, last_updated)
        VALUES (?, ?, ?, ?, ?, ?)""",
        ("evidence-test.com", "EvidenceCo", "https://evidence-test.com",
         "pending", now(), now()),
    )
    conn.commit()
    company = conn.execute(
        "SELECT id FROM brv_companies WHERE domain=?", ("evidence-test.com",)
    ).fetchone()

    conn.execute(
        "INSERT INTO brv_people (company_id, name, title, linkedin_url, source, confidence, created_at) VALUES (?,?,?,?,?,?,?)",
        (company["id"], "Jane Smith", "CEO",
         "https://linkedin.com/in/janesmith", "linkedin_import", 0.9, now()),
    )
    conn.commit()
    person = conn.execute(
        "SELECT id FROM brv_people WHERE linkedin_url=?",
        ("https://linkedin.com/in/janesmith",),
    ).fetchone()

    conn.execute(
        "INSERT INTO brv_evidence (company_id, person_id, tool_name, evidence_type, url, snippet, created_at) VALUES (?,?,?,?,?,?,?)",
        (company["id"], person["id"], "linkedin_importer",
         "person_discovered", "https://linkedin.com/in/janesmith",
         "Jane Smith - CEO at EvidenceCo", now()),
    )
    conn.commit()

    evidence = conn.execute(
        "SELECT * FROM brv_evidence WHERE evidence_type=?", ("person_discovered",)
    ).fetchall()
    assert len(evidence) == 1
    assert evidence[0]["tool_name"] == "linkedin_importer"
    conn.close()


def test_insert_source_run(temp_db):
    from init_db import get_db
    conn = get_db()
    conn.execute(
        """INSERT INTO brv_companies
        (domain, name, website, status, first_seen, last_updated)
        VALUES (?, ?, ?, ?, ?, ?)""",
        ("sourcerun-test.com", "SourceRunCo", "https://sourcerun-test.com",
         "pending", now(), now()),
    )
    conn.commit()
    company = conn.execute(
        "SELECT id FROM brv_companies WHERE domain=?", ("sourcerun-test.com",)
    ).fetchone()

    conn.execute(
        "INSERT INTO brv_source_runs (company_id, tool_name, status, started_at, finished_at, summary) VALUES (?,?,?,?,?,?)",
        (company["id"], "website_crawler", "success", now(), now(),
         '{"emails_found": 1, "phones_found": 1}'),
    )
    conn.commit()

    runs = conn.execute(
        "SELECT * FROM brv_source_runs WHERE company_id=?", (company["id"],)
    ).fetchall()
    assert len(runs) == 1
    assert runs[0]["status"] == "success"
    conn.close()


def test_insert_score(temp_db):
    from init_db import get_db
    conn = get_db()
    conn.execute(
        """INSERT INTO brv_companies
        (domain, name, website, status, first_seen, last_updated)
        VALUES (?, ?, ?, ?, ?, ?)""",
        ("score-test.com", "ScoreCo", "https://score-test.com",
         "pending", now(), now()),
    )
    conn.commit()
    company = conn.execute(
        "SELECT id FROM brv_companies WHERE domain=?", ("score-test.com",)
    ).fetchone()

    conn.execute(
        "INSERT INTO brv_scores (company_id, infrastructure_score, contact_score, people_score, evidence_score, total_score, recommendation, created_at) VALUES (?,?,?,?,?,?,?,?)",
        (company["id"], 25, 20, 18, 10, 73, "high_value", now()),
    )
    conn.commit()

    score = conn.execute(
        "SELECT * FROM brv_scores WHERE company_id=?", (company["id"],)
    ).fetchone()
    assert score is not None
    assert score["total_score"] == 73
    conn.close()


def test_cascade_delete_cleans_orphans(temp_db):
    from init_db import get_db
    conn = get_db()
    conn.execute(
        """INSERT INTO brv_companies
        (domain, name, website, status, first_seen, last_updated)
        VALUES (?, ?, ?, ?, ?, ?)""",
        ("cascade-test.com", "CascadeCo", "https://cascade-test.com",
         "pending", now(), now()),
    )
    conn.commit()
    company = conn.execute(
        "SELECT id FROM brv_companies WHERE domain=?", ("cascade-test.com",)
    ).fetchone()

    conn.execute(
        "INSERT INTO brv_contacts (company_id, type, value, source, created_at) VALUES (?,?,?,?,?)",
        (company["id"], "email", "cascade@test.com", "test", now()),
    )
    conn.execute(
        "INSERT INTO brv_people (company_id, name, title, source, created_at) VALUES (?,?,?,?,?)",
        (company["id"], "Cascade Person", "Manager", "test", now()),
    )
    conn.execute(
        "INSERT INTO brv_scores (company_id, total_score, created_at) VALUES (?,?,?)",
        (company["id"], 50, now()),
    )
    conn.commit()

    # Delete company — CASCADE should remove contacts/people/scores
    conn.execute("DELETE FROM brv_companies WHERE id=?", (company["id"],))
    conn.commit()

    row = conn.execute(
        "SELECT id FROM brv_companies WHERE domain=?", ("cascade-test.com",)
    ).fetchone()
    assert row is None

    contacts = conn.execute(
        "SELECT COUNT(*) FROM brv_contacts WHERE company_id=?", (company["id"],)
    ).fetchone()[0]
    assert contacts == 0, f"Expected 0 orphan contacts, got {contacts}"
    conn.close()


# ═══════════════════════════════════════════
# v1 → v2 Migration Tests
# ═══════════════════════════════════════════
import sqlite3 as _sqlite3
import tempfile as _tempfile
import os as _os

def _migration_test_fixture():
    """Create temp v1 db, run migration, return (conn, path)."""
    fd, path = _tempfile.mkstemp(suffix='.db', prefix='brv_test_')
    _os.close(fd)
    conn = _sqlite3.connect(path)
    # Bootstrap v1 schema using init_db's existing create_tables()
    from init_db import create_tables, migrate_v1_to_v2
    create_tables(conn)
    # Run v1→v2 migration
    migrate_v1_to_v2(conn)
    return conn, path


def test_migration_creates_email_patterns_table():
    conn, path = _migration_test_fixture()
    tables = [r[0] for r in conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table'"
    ).fetchall()]
    assert 'brv_email_patterns' in tables
    cols = [r[1] for r in conn.execute('PRAGMA table_info(brv_email_patterns)')]
    assert 'company_id' in cols
    assert 'pattern' in cols
    assert 'confidence' in cols
    conn.close(); _os.unlink(path)


def test_migration_adds_contact_verification_status():
    conn, path = _migration_test_fixture()
    cols = [r[1] for r in conn.execute('PRAGMA table_info(brv_contacts)')]
    assert 'verification_status' in cols
    assert 'last_verified_at' in cols
    # Verify default value
    conn.execute("INSERT INTO brv_companies(domain, name, website, first_seen, last_updated) VALUES('t.com','T','t.com',datetime('now'),datetime('now'))")
    cid = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
    conn.execute("INSERT INTO brv_contacts(company_id,type,value,source,created_at) VALUES(?,'email','x@t.com','test',datetime('now'))", (cid,))
    row = conn.execute("SELECT verification_status FROM brv_contacts WHERE company_id=?", (cid,)).fetchone()
    assert row[0] == 'raw'
    conn.close(); _os.unlink(path)


def test_migration_adds_people_department_seniority():
    conn, path = _migration_test_fixture()
    cols = [r[1] for r in conn.execute('PRAGMA table_info(brv_people)')]
    assert 'department' in cols
    assert 'seniority' in cols
    conn.close(); _os.unlink(path)


def test_migration_adds_company_linkedin_fields():
    conn, path = _migration_test_fixture()
    cols = [r[1] for r in conn.execute('PRAGMA table_info(brv_companies)')]
    assert 'linkedin_company_url' in cols
    assert 'linkedin_employee_count' in cols
    assert 'linkedin_industry' in cols
    assert 'address' in cols
    assert 'city' in cols
    assert 'maps_url' in cols
    conn.close(); _os.unlink(path)


def test_migration_creates_dedup_indexes():
    conn, path = _migration_test_fixture()
    indexes = [r[0] for r in conn.execute(
        "SELECT name FROM sqlite_master WHERE type='index'"
    )]
    assert 'idx_contacts_dedup' in indexes
    assert 'idx_evidence_dedup' in indexes
    conn.close(); _os.unlink(path)


def test_migration_adds_run_group_id():
    conn, path = _migration_test_fixture()
    cols = [r[1] for r in conn.execute('PRAGMA table_info(brv_source_runs)')]
    assert 'run_group_id' in cols
    conn.close(); _os.unlink(path)


def test_migration_sets_schema_version_to_2():
    conn, path = _migration_test_fixture()
    ver = conn.execute("SELECT MAX(version) FROM schema_version").fetchone()[0]
    assert ver == 2
    conn.close(); _os.unlink(path)


def test_apply_migrations_is_idempotent(tmp_path):
    conn = _sqlite3.connect(tmp_path / "brv_test.db")
    create_tables(conn)
    apply_migrations(conn)
    apply_migrations(conn)
    from init_db import verify_tables
    assert verify_tables(conn) is True
    conn.close()


def test_email_patterns_table_tracks_feedback_counts(tmp_path):
    conn = _sqlite3.connect(tmp_path / "brv_test.db")
    create_tables(conn)
    apply_migrations(conn)
    columns = {
        row[1]
        for row in conn.execute("PRAGMA table_info(brv_email_patterns)").fetchall()
    }
    assert {
        "domain",
        "pattern_type",
        "evidence_count",
        "success_count",
        "failure_count",
        "score",
        "last_checked_at",
    }.issubset(columns)
    conn.close()


def test_apply_migrations_repairs_v2_email_pattern_feedback_columns(tmp_path):
    conn = _sqlite3.connect(tmp_path / "brv_test.db")
    create_tables(conn)
    conn.execute("INSERT INTO schema_version (version, applied_at, description) VALUES (?, ?, ?)", (2, now(), "legacy v2"))
    conn.execute(
        """CREATE TABLE brv_email_patterns (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        company_id INTEGER NOT NULL UNIQUE,
        pattern TEXT NOT NULL,
        confidence REAL DEFAULT 0.0,
        examples TEXT,
        last_learned TEXT NOT NULL
        )"""
    )
    conn.commit()
    apply_migrations(conn)
    columns = {
        row[1]
        for row in conn.execute("PRAGMA table_info(brv_email_patterns)").fetchall()
    }
    assert {
        "domain",
        "pattern_type",
        "evidence_count",
        "success_count",
        "failure_count",
        "score",
        "last_checked_at",
    }.issubset(columns)
    conn.close()


def test_add_column_if_missing_does_not_hide_unknown_errors(tmp_path):
    from init_db import add_column_if_missing

    conn = _sqlite3.connect(tmp_path / "brv_test.db")
    create_tables(conn)
    try:
        add_column_if_missing(
            conn,
            "missing_table",
            "new_column",
            "ALTER TABLE missing_table ADD COLUMN new_column TEXT",
        )
    except _sqlite3.OperationalError:
        pass
    else:
        raise AssertionError("unknown migration errors must not be swallowed")
    conn.close()
