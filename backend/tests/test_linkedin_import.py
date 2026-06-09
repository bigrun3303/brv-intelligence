"""FastAPI tests for LinkedIn manual person imports."""
import sqlite3
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

BRV_BASE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(BRV_BASE / "backend"))
sys.path.insert(0, str(BRV_BASE / "data_base"))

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


def create_case(client):
    response = client.post("/api/cases", json={"domain": "example.com", "company_name": "Example Co"})
    assert response.status_code == 200
    return response.json()["case_id"]


def test_import_linkedin_profile_creates_person_candidate_and_evidence(client, isolated_db):
    case_id = create_case(client)

    response = client.post(
        f"/api/cases/{case_id}/linkedin-import",
        json={
            "profile_url": "https://www.linkedin.com/in/maria-santos-123/",
            "name": "Maria Santos",
            "title": "Procurement Manager",
            "snippet": "Maria Santos - Procurement Manager at Example Co",
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["case_id"] == case_id
    assert body["entity_type"] == "PERSON"
    assert body["display_name"] == "Maria Santos"
    assert body["source_type"] == "IMPORTED"
    assert body["status"] == "manual_review"
    assert body["confidence"] == 0.45

    conn = sqlite3.connect(isolated_db)
    rows = conn.execute(
        "SELECT entity_type, display_name, normalized_key, source_type, status FROM brv_entity_candidates"
    ).fetchall()
    evidence = conn.execute(
        "SELECT candidate_id, tool_name, evidence_type, source_url, snippet, signal FROM brv_blackboard_evidence"
    ).fetchall()
    conn.close()

    assert rows == [("PERSON", "Maria Santos", "linkedin:maria-santos-123", "IMPORTED", "manual_review")]
    assert evidence == [
        (
            body["candidate_id"],
            "linkedin_manual_import",
            "PERSON_CANDIDATE",
            "https://www.linkedin.com/in/maria-santos-123/",
            "Maria Santos - Procurement Manager at Example Co",
            "public_profile_url_manual_import",
        )
    ]


def test_import_linkedin_profile_rejects_non_public_profile_url(client):
    case_id = create_case(client)

    response = client.post(
        f"/api/cases/{case_id}/linkedin-import",
        json={"profile_url": "https://www.linkedin.com/company/example/", "name": "Example"},
    )

    assert response.status_code == 422


def test_import_linkedin_profile_requires_existing_case(client):
    response = client.post(
        "/api/cases/case_missing/linkedin-import",
        json={"profile_url": "https://linkedin.com/in/john-lee", "name": "John Lee"},
    )

    assert response.status_code == 404
