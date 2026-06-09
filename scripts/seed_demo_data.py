#!/usr/bin/env python3
"""Seed demo data — optional script for demonstration purposes.

Uses FICTITIOUS companies/contacts. No real business data.
Run: docker compose exec brv python /app/scripts/seed_demo_data.py
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "data_base"))

import sqlite3
from datetime import datetime, timezone
from init_db import get_db

DEMO_COMPANIES = [
    {"domain": "demo-steel-fze.com", "name": "Demo Steel FZE",
     "website": "https://demo-steel-fze.com",
     "country": "UAE", "description": "Fictional steel trading company for demonstration"},
    {"domain": "demo-construction.ae", "name": "Demo Construction Materials LLC",
     "website": "https://demo-construction.ae",
     "country": "UAE", "description": "Fictional construction materials supplier for demonstration"},
    {"domain": "demo-metalworks.com", "name": "Demo Metalworks Co.",
     "website": "https://demo-metalworks.com",
     "country": "Saudi Arabia", "description": "Fictional metal fabrication company for demonstration"},
]

DEMO_CONTACTS = {
    "demo-steel-fze.com": [
        {"type": "email", "value": "info@demo-steel-fze.com", "source": "demo_seed"},
        {"type": "email", "value": "sales@demo-steel-fze.com", "source": "demo_seed"},
        {"type": "phone", "value": "+971 4 555 0100", "source": "demo_seed"},
    ],
    "demo-construction.ae": [
        {"type": "email", "value": "contact@demo-construction.ae", "source": "demo_seed"},
        {"type": "phone", "value": "+971 2 555 0200", "source": "demo_seed"},
    ],
    "demo-metalworks.com": [
        {"type": "email", "value": "info@demo-metalworks.com", "source": "demo_seed"},
    ],
}


def seed():
    conn = get_db()
    now = datetime.now(timezone.utc).isoformat()
    added_co, added_ct = 0, 0

    for c in DEMO_COMPANIES:
        existing = conn.execute(
            "SELECT id FROM brv_companies WHERE domain=?", (c["domain"],)
        ).fetchone()
        if existing:
            print(f"  SKIP (exists): {c['domain']}")
            continue
        conn.execute(
            "INSERT INTO brv_companies(domain,name,website,country,description,status,first_seen,last_updated) "
            "VALUES(?,?,?,?,?,?,?,?)",
            (c["domain"], c["name"], c["website"], c["country"],
             c["description"], "pending", now, now)
        )
        added_co += 1
        print(f"  ADDED: {c['domain']} ({c['name']})")

    conn.commit()

    for domain, contacts in DEMO_CONTACTS.items():
        company = conn.execute(
            "SELECT id FROM brv_companies WHERE domain=?", (domain,)
        ).fetchone()
        if not company:
            continue
        cid = company["id"]
        for ct in contacts:
            existing = conn.execute(
                "SELECT id FROM brv_contacts WHERE company_id=? AND type=? AND value=?",
                (cid, ct["type"], ct["value"])
            ).fetchone()
            if existing:
                continue
            conn.execute(
                "INSERT INTO brv_contacts(company_id,type,value,source,created_at) "
                "VALUES(?,?,?,?,?)",
                (cid, ct["type"], ct["value"], ct["source"], now)
            )
            added_ct += 1

    conn.commit()
    conn.close()
    print(f"\nDone: {added_co} companies, {added_ct} contacts added")


if __name__ == "__main__":
    seed()
