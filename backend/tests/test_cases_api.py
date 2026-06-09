"""FastAPI tests for Case + Evidence Blackboard endpoints."""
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


def test_create_case_writes_isolated_db(client, isolated_db):
    response = client.post(
        "/api/cases",
        json={
            "domain": "example.com",
            "company_name": "Example Co",
            "region": "middle_east",
            "product_context": "GI Coil",
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["case_id"].startswith("case_")
    assert body["domain"] == "example.com"
    assert body["company_name"] == "Example Co"
    assert body["status"] == "open"

    conn = sqlite3.connect(isolated_db)
    rows = conn.execute("SELECT case_id, domain, company_name FROM brv_cases").fetchall()
    conn.close()
    assert rows == [(body["case_id"], "example.com", "Example Co")]


def test_add_evidence_to_case(client, isolated_db):
    case_response = client.post("/api/cases", json={"domain": "example.com"})
    assert case_response.status_code == 200
    case_id = case_response.json()["case_id"]

    response = client.post(
        f"/api/cases/{case_id}/evidence",
        json={
            "tool_name": "website_crawler",
            "evidence_type": "PERSON_TITLE",
            "source_url": "https://example.com/team",
            "snippet": "David Brown, Procurement Manager",
            "signal": "title_match",
            "polarity": "supporting",
            "confidence_delta": 0.15,
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["case_id"] == case_id
    assert body["tool_name"] == "website_crawler"
    assert body["polarity"] == "supporting"

    conn = sqlite3.connect(isolated_db)
    rows = conn.execute(
        "SELECT case_id, tool_name, evidence_type, snippet FROM brv_blackboard_evidence"
    ).fetchall()
    conn.close()
    assert rows == [(case_id, "website_crawler", "PERSON_TITLE", "David Brown, Procurement Manager")]


def test_add_evidence_requires_existing_case(client):
    response = client.post(
        "/api/cases/case_missing/evidence",
        json={"tool_name": "website_crawler", "evidence_type": "TEST"},
    )
    assert response.status_code == 404


def test_email_pattern_feedback_writes_evidence(client, isolated_db):
    case_response = client.post("/api/cases", json={"domain": "example.com"})
    assert case_response.status_code == 200
    case_id = case_response.json()["case_id"]

    response = client.post(
        f"/api/cases/{case_id}/email-pattern-feedback",
        json={
            "tool_name": "email_pattern_feedback",
            "evidence_type": "EMAIL_PATTERN_FEEDBACK",
            "snippet": "first.last received opposing validator signal",
            "signal": "validator_no_result",
            "polarity": "opposing",
            "confidence_delta": -0.1,
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["case_id"] == case_id
    assert body["evidence_type"] == "EMAIL_PATTERN_FEEDBACK"
    assert body["polarity"] == "opposing"

    conn = sqlite3.connect(isolated_db)
    rows = conn.execute(
        "SELECT case_id, tool_name, evidence_type, signal, polarity FROM brv_blackboard_evidence"
    ).fetchall()
    conn.close()
    assert rows == [(case_id, "email_pattern_feedback", "EMAIL_PATTERN_FEEDBACK", "validator_no_result", "opposing")]
