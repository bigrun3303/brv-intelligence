"""FastAPI tests for investigation workbench endpoints."""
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
    response = client.post(
        "/api/cases",
        json={"domain": "example.com", "company_name": "Example Co", "region": "middle_east"},
    )
    assert response.status_code == 200
    return response.json()["case_id"]


def insert_candidate(conn, case_id, candidate_id, entity_type, name, confidence=0.72, status="manual_review"):
    conn.execute(
        """INSERT INTO brv_entity_candidates
        (case_id, candidate_id, entity_type, display_name, normalized_key, source_type, status, confidence, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)""",
        (case_id, candidate_id, entity_type, name, name.lower().replace(" ", ":"), "IMPORTED", status, confidence),
    )


def insert_evidence(conn, case_id, candidate_id, tool, evidence_type, snippet, signal="supporting_signal"):
    conn.execute(
        """INSERT INTO brv_blackboard_evidence
        (case_id, candidate_id, tool_name, evidence_type, source_url, snippet, signal, polarity, confidence_delta, captured_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)""",
        (case_id, candidate_id, tool, evidence_type, "https://example.com/team", snippet, signal, "supporting", 0.1),
    )


def test_case_workbench_returns_people_email_and_evidence_cards(client, isolated_db):
    case_id = create_case(client)
    conn = sqlite3.connect(isolated_db)
    insert_candidate(conn, case_id, "cand_person", "PERSON", "Maria Santos", 0.81)
    insert_candidate(conn, case_id, "cand_email", "EMAIL", "maria.santos@example.com", 0.54, "guessed")
    insert_evidence(conn, case_id, "cand_person", "website_crawler", "PERSON_TITLE", "Maria Santos - Procurement Manager")
    insert_evidence(conn, case_id, "cand_person", "linkedin_manual_import", "PERSON_CANDIDATE", "LinkedIn public profile imported")
    insert_evidence(conn, case_id, "cand_email", "email_pattern_feedback", "EMAIL_PATTERN_FEEDBACK", "first.last pattern generated; holehe pending", "pattern:first.last")
    conn.commit()
    conn.close()

    response = client.get(f"/api/cases/{case_id}/workbench")

    assert response.status_code == 200
    body = response.json()
    assert body["case"]["case_id"] == case_id
    assert body["peopleCards"] == [
        {
            "candidate_id": "cand_person",
            "name": "Maria Santos",
            "title": "Maria Santos - Procurement Manager",
            "companyAffinity": 1.0,
            "sourceCount": 2,
            "confidence": 0.81,
            "status": "manual_review",
            "evidence": [
                {
                    "tool_name": "website_crawler",
                    "evidence_type": "PERSON_TITLE",
                    "source_url": "https://example.com/team",
                    "snippet": "Maria Santos - Procurement Manager",
                    "signal": "supporting_signal",
                },
                {
                    "tool_name": "linkedin_manual_import",
                    "evidence_type": "PERSON_CANDIDATE",
                    "source_url": "https://example.com/team",
                    "snippet": "LinkedIn public profile imported",
                    "signal": "supporting_signal",
                },
            ],
        }
    ]
    assert body["emailCards"] == [
        {
            "candidate_id": "cand_email",
            "email": "maria.santos@example.com",
            "pattern": "first.last",
            "verificationSignals": ["pattern:first.last"],
            "failureFeedback": [],
            "nextCandidate": "maria.santos@example.com",
            "confidence": 0.54,
            "status": "guessed",
        }
    ]
    assert body["reviewQueue"] == [
        {"candidate_id": "cand_person", "display_name": "Maria Santos", "entity_type": "PERSON", "status": "manual_review", "confidence": 0.81}
    ]


def test_update_candidate_status_moves_item_out_of_review_queue(client, isolated_db):
    case_id = create_case(client)
    conn = sqlite3.connect(isolated_db)
    insert_candidate(conn, case_id, "cand_person", "PERSON", "Maria Santos", 0.81)
    conn.commit()
    conn.close()

    response = client.put("/api/candidates/cand_person/status", json={"status": "supported"})

    assert response.status_code == 200
    assert response.json()["status"] == "supported"
    queue = client.get(f"/api/cases/{case_id}/workbench").json()["reviewQueue"]
    assert queue == []
