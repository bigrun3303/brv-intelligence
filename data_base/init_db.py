#!/usr/bin/env python3
"""
BRV Database Initialization Script

Creates brv.db in the data_base directory.
Handles schema versioning and future migrations.

Usage:
    python3 init_db.py              # Create/upgrade database
    python3 init_db.py --status     # Show current schema version
    python3 init_db.py --verify     # Verify all tables exist
"""

import sqlite3
import os
import sys
from pathlib import Path
from datetime import datetime, timezone

# ── Paths ──
DB_DIR = Path(__file__).resolve().parent
DB_PATH = DB_DIR / "brv.db"

CURRENT_SCHEMA_VERSION = 2

def get_db_path():
    """返回 DB 路径，优先读取 BRV_DB_PATH 环境变量（测试隔离用）。"""
    override = os.environ.get("BRV_DB_PATH")
    if override:
        return Path(override)
    return DB_DIR / "brv.db"

EXPECTED_TABLES = [
    "schema_version",
    "brv_companies",
    "brv_contacts",
    "brv_people",
    "brv_evidence",
    "brv_source_runs",
    "brv_scores",
    "brv_email_patterns",
    "brv_workflow_runs",
    "brv_cases",
    "brv_entity_candidates",
    "brv_blackboard_evidence",
]

# ── Column-level schema expectations ──
EXPECTED_COLUMNS = {
    "schema_version": ["version", "applied_at", "description"],
    "brv_companies": [
        "id", "domain", "name", "website", "country", "description",
        "employee_count", "industry_tags", "theharvester_hosts",
        "theharvester_ips", "theharvester_urls", "status",
        "first_seen", "last_updated", "address", "city", "maps_url",
        "linkedin_company_url", "linkedin_employee_count", "linkedin_industry",
    ],
    "brv_contacts": [
        "id", "company_id", "type", "value", "subtype", "source",
        "source_url", "confidence", "created_at",
        "verification_status", "last_verified_at",
    ],
    "brv_people": [
        "id", "company_id", "name", "title", "linkedin_url",
        "source", "source_url", "confidence", "email_candidate",
        "email_confidence", "created_at", "department", "seniority",
    ],
    "brv_evidence": [
        "id", "company_id", "person_id", "contact_id",
        "tool_name", "evidence_type", "url", "snippet", "created_at",
    ],
    "brv_source_runs": [
        "id", "company_id", "tool_name", "status", "started_at",
        "finished_at", "error_message", "summary", "run_group_id",
    ],
    "brv_scores": [
        "id", "company_id", "infrastructure_score", "contact_score",
        "people_score", "evidence_score", "total_score",
        "recommendation", "created_at",
    ],
    "brv_email_patterns": [
        "id", "company_id", "pattern", "confidence", "examples",
        "last_learned", "domain", "pattern_type", "evidence_count",
        "success_count", "failure_count", "score", "last_checked_at",
    ],
    "brv_workflow_runs": [
        "id", "run_id", "domain", "stage", "status", "summary",
        "error_msg", "started_at", "finished_at", "created_at",
    ],
    "brv_cases": [
        "id", "case_id", "company_id", "domain", "company_name",
        "region", "product_context", "status", "created_at", "updated_at",
    ],
    "brv_entity_candidates": [
        "id", "case_id", "candidate_id", "entity_type", "display_name",
        "normalized_key", "source_type", "status", "confidence",
        "created_at", "updated_at",
    ],
    "brv_blackboard_evidence": [
        "id", "case_id", "candidate_id", "tool_name", "evidence_type",
        "source_url", "snippet", "signal", "polarity",
        "confidence_delta", "captured_at",
    ],
}


def get_missing_columns(conn) -> dict:
    """返回每表缺列的 dict。空 dict 表示完全健康。"""
    missing = {}
    for table, expected_cols in EXPECTED_COLUMNS.items():
        try:
            rows = conn.execute(f"PRAGMA table_info({table})").fetchall()
            actual = {row["name"] if isinstance(row, sqlite3.Row) else row[1]
                      for row in rows}
            missing_cols = [c for c in expected_cols if c not in actual]
            if missing_cols:
                missing[table] = missing_cols
        except Exception:
            missing[table] = ["TABLE_NOT_FOUND"]
    return missing


def verify_schema(conn) -> dict:
    """统一的 schema 验证，同时检查缺表和缺列。"""
    missing_tables = get_missing_tables(conn)
    missing_columns = get_missing_columns(conn)
    schema_valid = not missing_tables and not missing_columns
    return {
        "missingTables": missing_tables,
        "missingColumns": missing_columns,
        "schemaValid": schema_valid,
    }


def column_exists(conn, table, column):
    rows = conn.execute(f"PRAGMA table_info({table})").fetchall()
    return any((row["name"] if isinstance(row, sqlite3.Row) else row[1]) == column for row in rows)


def add_column_if_missing(conn, table, column, ddl):
    if not column_exists(conn, table, column):
        conn.execute(ddl)


def ensure_v2_compat_columns(conn):
    for table, column, sql in [
        ("brv_contacts", "verification_status", "ALTER TABLE brv_contacts ADD COLUMN verification_status TEXT DEFAULT 'raw'"),
        ("brv_contacts", "last_verified_at", "ALTER TABLE brv_contacts ADD COLUMN last_verified_at TEXT"),
        ("brv_email_patterns", "domain", "ALTER TABLE brv_email_patterns ADD COLUMN domain TEXT"),
        ("brv_email_patterns", "pattern_type", "ALTER TABLE brv_email_patterns ADD COLUMN pattern_type TEXT"),
        ("brv_email_patterns", "evidence_count", "ALTER TABLE brv_email_patterns ADD COLUMN evidence_count INTEGER DEFAULT 0"),
        ("brv_email_patterns", "success_count", "ALTER TABLE brv_email_patterns ADD COLUMN success_count INTEGER DEFAULT 0"),
        ("brv_email_patterns", "failure_count", "ALTER TABLE brv_email_patterns ADD COLUMN failure_count INTEGER DEFAULT 0"),
        ("brv_email_patterns", "score", "ALTER TABLE brv_email_patterns ADD COLUMN score REAL DEFAULT 0"),
        ("brv_email_patterns", "last_checked_at", "ALTER TABLE brv_email_patterns ADD COLUMN last_checked_at TEXT"),
        ("brv_people", "department", "ALTER TABLE brv_people ADD COLUMN department TEXT"),
        ("brv_people", "seniority", "ALTER TABLE brv_people ADD COLUMN seniority TEXT"),
        ("brv_companies", "address", "ALTER TABLE brv_companies ADD COLUMN address TEXT"),
        ("brv_companies", "city", "ALTER TABLE brv_companies ADD COLUMN city TEXT"),
        ("brv_companies", "maps_url", "ALTER TABLE brv_companies ADD COLUMN maps_url TEXT"),
        ("brv_companies", "linkedin_company_url", "ALTER TABLE brv_companies ADD COLUMN linkedin_company_url TEXT"),
        ("brv_companies", "linkedin_employee_count", "ALTER TABLE brv_companies ADD COLUMN linkedin_employee_count INTEGER"),
        ("brv_companies", "linkedin_industry", "ALTER TABLE brv_companies ADD COLUMN linkedin_industry TEXT"),
        ("brv_source_runs", "run_group_id", "ALTER TABLE brv_source_runs ADD COLUMN run_group_id TEXT"),
        ("brv_workflow_runs", "created_at", "ALTER TABLE brv_workflow_runs ADD COLUMN created_at TEXT"),
    ]:
        add_column_if_missing(conn, table, column, sql)

    for sql in [
        "CREATE UNIQUE INDEX IF NOT EXISTS idx_contacts_dedup ON brv_contacts(company_id, type, value)",
        "CREATE UNIQUE INDEX IF NOT EXISTS idx_evidence_dedup ON brv_evidence(company_id, COALESCE(person_id,0), tool_name, evidence_type)",
        "CREATE UNIQUE INDEX IF NOT EXISTS idx_people_linkedin ON brv_people(linkedin_url) WHERE linkedin_url IS NOT NULL",
    ]:
        conn.execute(sql)
    conn.commit()


def migrate_v1_to_v2(conn):
    """BRV v1 -> v2: Fill 7 critical gaps."""
    print("[migrate] v1 -> v2 START")

    # 1. New brv_email_patterns table
    conn.execute("""
        CREATE TABLE IF NOT EXISTS brv_email_patterns (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER NOT NULL UNIQUE,
            pattern TEXT NOT NULL,
            confidence REAL DEFAULT 0.0,
            examples TEXT,
            last_learned TEXT NOT NULL,
            FOREIGN KEY (company_id) REFERENCES brv_companies(id) ON DELETE CASCADE
        )
    """)

    # 2-6. Ensure all v2 compatibility columns and indexes are present.
    ensure_v2_compat_columns(conn)

    # 7. Bump schema version
    conn.execute(
        "INSERT INTO schema_version (version, applied_at, description) VALUES (?, ?, ?)",
        (2, now(), "v2: 7 gaps filled"),
    )
    conn.commit()
    print("[migrate] v1 -> v2 DONE")


def now():
    return datetime.now(timezone.utc).isoformat()


def get_db():
    conn = sqlite3.connect(str(get_db_path()))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def create_tables(conn):
    conn.executescript("""
        -- Schema version tracking
        CREATE TABLE IF NOT EXISTS schema_version (
            version INTEGER PRIMARY KEY,
            applied_at TEXT NOT NULL,
            description TEXT
        );

        -- Company master table
        CREATE TABLE IF NOT EXISTS brv_companies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            domain TEXT NOT NULL UNIQUE,
            name TEXT,
            website TEXT,
            country TEXT,
            description TEXT,
            employee_count INTEGER,
            industry_tags TEXT,
            theharvester_hosts TEXT,
            theharvester_ips TEXT,
            theharvester_urls TEXT,
            status TEXT DEFAULT 'pending',
            first_seen TEXT NOT NULL,
            last_updated TEXT NOT NULL
        );

        -- Contacts (emails, phones, socials)
        CREATE TABLE IF NOT EXISTS brv_contacts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER NOT NULL,
            type TEXT NOT NULL,
            value TEXT NOT NULL,
            subtype TEXT,
            source TEXT NOT NULL,
            source_url TEXT,
            confidence REAL DEFAULT 1.0,
            created_at TEXT NOT NULL,
            FOREIGN KEY (company_id) REFERENCES brv_companies(id) ON DELETE CASCADE
        );

        -- People
        CREATE TABLE IF NOT EXISTS brv_people (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            title TEXT,
            linkedin_url TEXT UNIQUE,
            source TEXT NOT NULL,
            source_url TEXT,
            confidence REAL DEFAULT 0.5,
            email_candidate TEXT,
            email_confidence REAL,
            created_at TEXT NOT NULL,
            FOREIGN KEY (company_id) REFERENCES brv_companies(id) ON DELETE CASCADE
        );

        -- Evidence chain
        CREATE TABLE IF NOT EXISTS brv_evidence (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER,
            person_id INTEGER,
            contact_id INTEGER,
            tool_name TEXT NOT NULL,
            evidence_type TEXT NOT NULL,
            url TEXT,
            snippet TEXT,
            created_at TEXT NOT NULL,
            FOREIGN KEY (company_id) REFERENCES brv_companies(id) ON DELETE SET NULL,
            FOREIGN KEY (person_id) REFERENCES brv_people(id) ON DELETE SET NULL,
            FOREIGN KEY (contact_id) REFERENCES brv_contacts(id) ON DELETE SET NULL
        );

        -- Tool execution log
        CREATE TABLE IF NOT EXISTS brv_source_runs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER NOT NULL,
            tool_name TEXT NOT NULL,
            status TEXT NOT NULL,
            started_at TEXT,
            finished_at TEXT,
            error_message TEXT,
            summary TEXT,
            FOREIGN KEY (company_id) REFERENCES brv_companies(id) ON DELETE CASCADE
        );

        -- Scoring
        CREATE TABLE IF NOT EXISTS brv_scores (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER NOT NULL UNIQUE,
            infrastructure_score REAL DEFAULT 0,
            contact_score REAL DEFAULT 0,
            people_score REAL DEFAULT 0,
            evidence_score REAL DEFAULT 0,
            total_score REAL DEFAULT 0,
            recommendation TEXT,
            created_at TEXT NOT NULL,
            FOREIGN KEY (company_id) REFERENCES brv_companies(id) ON DELETE CASCADE
        );

        -- Workflow run status for API-triggered research
        CREATE TABLE IF NOT EXISTS brv_workflow_runs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            run_id TEXT NOT NULL,
            domain TEXT NOT NULL,
            stage TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending',
            summary TEXT,
            error_msg TEXT,
            started_at TEXT,
            finished_at TEXT,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );

        CREATE INDEX IF NOT EXISTS idx_workflow_runs_run_id ON brv_workflow_runs(run_id);
        CREATE INDEX IF NOT EXISTS idx_workflow_runs_domain ON brv_workflow_runs(domain);
        CREATE INDEX IF NOT EXISTS idx_workflow_runs_status ON brv_workflow_runs(status);

        -- Case + Evidence Blackboard
        CREATE TABLE IF NOT EXISTS brv_cases (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            case_id TEXT NOT NULL UNIQUE,
            company_id INTEGER,
            domain TEXT NOT NULL,
            company_name TEXT,
            region TEXT,
            product_context TEXT,
            status TEXT NOT NULL DEFAULT 'open' CHECK(status IN ('open', 'running', 'closed', 'manual_review')),
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            FOREIGN KEY (company_id) REFERENCES brv_companies(id) ON DELETE SET NULL
        );

        CREATE TABLE IF NOT EXISTS brv_entity_candidates (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            case_id TEXT NOT NULL,
            candidate_id TEXT NOT NULL UNIQUE,
            entity_type TEXT NOT NULL CHECK(entity_type IN ('COMPANY', 'PERSON', 'EMAIL', 'PHONE', 'SOCIAL', 'ADDRESS')),
            display_name TEXT NOT NULL,
            normalized_key TEXT,
            source_type TEXT NOT NULL DEFAULT 'AUTOMATED' CHECK(source_type IN ('AUTOMATED', 'HUMAN', 'IMPORTED')),
            status TEXT NOT NULL DEFAULT 'candidate' CHECK(status IN ('guessed', 'candidate', 'checked', 'supported', 'high_confidence', 'rejected', 'manual_review')),
            confidence REAL DEFAULT 0,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            FOREIGN KEY (case_id) REFERENCES brv_cases(case_id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS brv_blackboard_evidence (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            case_id TEXT NOT NULL,
            candidate_id TEXT,
            tool_name TEXT NOT NULL,
            evidence_type TEXT NOT NULL,
            source_url TEXT,
            snippet TEXT,
            signal TEXT,
            polarity TEXT NOT NULL DEFAULT 'supporting' CHECK(polarity IN ('supporting', 'opposing', 'neutral')),
            confidence_delta REAL DEFAULT 0,
            captured_at TEXT NOT NULL,
            FOREIGN KEY (case_id) REFERENCES brv_cases(case_id) ON DELETE CASCADE,
            FOREIGN KEY (candidate_id) REFERENCES brv_entity_candidates(candidate_id) ON DELETE SET NULL
        );

        CREATE INDEX IF NOT EXISTS idx_cases_case_id ON brv_cases(case_id);
        CREATE INDEX IF NOT EXISTS idx_candidates_case_id ON brv_entity_candidates(case_id);
        CREATE INDEX IF NOT EXISTS idx_candidates_normalized_key ON brv_entity_candidates(normalized_key);
        CREATE INDEX IF NOT EXISTS idx_evidence_case_id ON brv_blackboard_evidence(case_id);
        CREATE INDEX IF NOT EXISTS idx_evidence_candidate_id ON brv_blackboard_evidence(candidate_id);
    """)
    conn.commit()


def apply_migrations(conn):
    row = conn.execute(
        "SELECT MAX(version) FROM schema_version"
    ).fetchone()
    current = row[0] if row[0] else 0

    if current < 1:
        conn.execute(
            "INSERT INTO schema_version (version, applied_at, description) VALUES (?, ?, ?)",
            (1, now(), "Initial schema — Phase 3 tables"),
        )
        conn.commit()

    if current < 2:
        migrate_v1_to_v2(conn)
    else:
        ensure_v2_compat_columns(conn)

    # Future migration example:
    # if current < 3:
    #     conn.execute("ALTER TABLE brv_people ADD COLUMN phone TEXT")
    #     conn.execute("INSERT INTO schema_version (version, applied_at, description) VALUES (?, ?, ?)",
    #         (2, now(), "Add phone column to brv_people"))
    #     conn.commit()


def get_missing_tables(conn):
    rows = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
    ).fetchall()
    actual = {r["name"] if isinstance(r, sqlite3.Row) else r[0] for r in rows}
    return [table for table in EXPECTED_TABLES if table not in actual]


def verify_tables(conn):
    missing = get_missing_tables(conn)
    if missing:
        print(f"❌ Missing tables: {missing}")
        return False
    print(f"✅ All {len(EXPECTED_TABLES)} tables present")
    return True


def show_status(conn):
    row = conn.execute(
        "SELECT MAX(version) as version, applied_at FROM schema_version"
    ).fetchone()
    if row and row["version"]:
        print(f"Schema version: {row['version']} (applied {row['applied_at']})")
    else:
        print("No schema version found — database not initialized")

    count = conn.execute("SELECT COUNT(*) as c FROM brv_companies").fetchone()
    print(f"Companies: {count['c']}")


def main():
    DB_DIR.mkdir(parents=True, exist_ok=True)

    if "--status" in sys.argv:
        if not DB_PATH.exists():
            print("Database not yet created")
            return
        conn = get_db()
        show_status(conn)
        conn.close()
        return

    print(f"Database: {DB_PATH}")
    conn = get_db()
    create_tables(conn)
    apply_migrations(conn)

    if verify_tables(conn):
        show_status(conn)
        print(f"\n✅ Database ready: {DB_PATH}")
    else:
        print("\n❌ Database verification failed")

    conn.close()


if __name__ == "__main__":
    main()
