from __future__ import annotations

import json
from pathlib import Path
from typing import Any

SCHEMA_VERSION = "BRV0.1.0"


def _candidate_id(prefix: str, value: str) -> str:
    safe = "".join(ch.lower() if ch.isalnum() else "_" for ch in value).strip("_")
    return f"{prefix}_{safe or 'unknown'}"


def _company_candidate(raw: dict, run_id: str) -> dict:
    company = raw.get("company", {})
    domain = company.get("domain", "")
    return {
        "candidateId": _candidate_id("company", domain or company.get("name", "")),
        "entityType": "COMPANY",
        "source": "website_builtin",
        "sourceType": "AUTOMATED",
        "runId": run_id,
        "name": company.get("name", ""),
        "website": company.get("website", ""),
        "domain": domain,
        "country": company.get("country", ""),
        "provisionalEntityKey": f"company:domain:{domain}" if domain else f"company:name:{company.get('name', '')}",
    }


def _email_contact_candidate(email: dict, company_domain: str, run_id: str, source: str = "website_builtin") -> dict:
    value = email.get("value", "")
    return {
        "candidateId": _candidate_id("contact_email", value),
        "entityType": "CONTACT",
        "contactType": "EMAIL",
        "scope": "COMPANY",
        "source": source,
        "sourceType": "AUTOMATED",
        "runId": run_id,
        "value": value,
        "domain": company_domain,
        "sourceUrl": email.get("sourceUrl", ""),
        "provisionalEntityKey": f"contact:email:{value.lower()}",
    }


def _phone_contact_candidate(phone: dict, run_id: str) -> dict:
    value = phone.get("value", "")
    return {
        "candidateId": _candidate_id("contact_phone", value),
        "entityType": "CONTACT",
        "contactType": "PHONE",
        "scope": "COMPANY",
        "source": "website_builtin",
        "sourceType": "AUTOMATED",
        "runId": run_id,
        "value": value,
        "sourceUrl": phone.get("sourceUrl", ""),
        "provisionalEntityKey": f"contact:phone:{value}",
    }


def _person_candidate(person: dict, run_id: str) -> dict:
    name = person.get("name", "")
    company = person.get("company", "")
    return {
        "candidateId": _candidate_id("person", f"{name}_{company}"),
        "entityType": "PERSON",
        "source": "crosslinked",
        "sourceType": "AUTOMATED",
        "runId": run_id,
        "name": name,
        "title": person.get("title", ""),
        "company": company,
        "linkedinUrl": person.get("linkedinUrl", ""),
        "confidenceHint": person.get("confidenceHint"),
        "provisionalEntityKey": f"person:{name.lower()}:{company.lower()}",
    }


def _evidence_from_page(page: dict, run_id: str, index: int) -> dict:
    url = page.get("url", "")
    return {
        "schemaVersion": SCHEMA_VERSION,
        "evidenceId": f"ev_website_{index}",
        "runId": run_id,
        "source": "website_builtin",
        "evidenceType": "WEBPAGE_SNIPPET",
        "url": url,
        "title": page.get("title", ""),
        "snippet": page.get("snippet", ""),
        "rawSourceRef": url,
    }


def _emailfinder_evidence(item: dict, run_id: str, index: int) -> dict:
    url = item.get("url", "")
    return {
        "schemaVersion": SCHEMA_VERSION,
        "evidenceId": f"ev_emailfinder_{index}",
        "runId": run_id,
        "source": "emailfinder",
        "evidenceType": "WEBPAGE_SNIPPET",
        "url": url,
        "snippet": item.get("snippet", ""),
        "rawSourceRef": url,
    }


def _crosslinked_evidence(item: dict, run_id: str, index: int) -> dict:
    url = item.get("url", "")
    return {
        "schemaVersion": SCHEMA_VERSION,
        "evidenceId": f"ev_crosslinked_{index}",
        "runId": run_id,
        "source": "crosslinked",
        "evidenceType": "LINKEDIN_PUBLIC_SNIPPET",
        "url": url,
        "snippet": item.get("snippet", ""),
        "rawSourceRef": url,
    }


def _email_pattern_signal(pattern: dict, run_id: str, index: int, source: str) -> dict:
    return {
        "signalId": f"sig_{source}_email_pattern_{index}",
        "runId": run_id,
        "source": source,
        "signalType": "EMAIL_PATTERN",
        "pattern": pattern.get("pattern", ""),
        "example": pattern.get("example", ""),
        "confidenceHint": pattern.get("confidenceHint"),
    }


def _crosslinked_pattern_signal(person: dict, run_id: str, index: int) -> dict:
    return {
        "signalId": f"sig_crosslinked_email_pattern_{index}",
        "runId": run_id,
        "source": "crosslinked",
        "signalType": "EMAIL_PATTERN",
        "pattern": person.get("emailPattern", ""),
        "example": "",
        "confidenceHint": person.get("confidenceHint"),
    }


def adapt_website_builtin(raw_path: str | Path, run_id: str, node_id: str) -> dict:
    raw = json.loads(Path(raw_path).read_text(encoding="utf-8"))
    company_domain = raw.get("company", {}).get("domain", "")

    contacts: list[dict[str, Any]] = []
    contacts.extend(_email_contact_candidate(email, company_domain, run_id) for email in raw.get("emails", []))
    contacts.extend(_phone_contact_candidate(phone, run_id) for phone in raw.get("phones", []))

    evidence = [_evidence_from_page(page, run_id, index) for index, page in enumerate(raw.get("pages", []), start=1)]

    return {
        "schemaVersion": SCHEMA_VERSION,
        "runId": run_id,
        "nodeId": node_id,
        "toolName": "website_builtin",
        "status": "SUCCESS",
        "candidates": {
            "companies": [_company_candidate(raw, run_id)],
            "people": [],
            "contacts": contacts,
        },
        "signals": [],
        "evidence": evidence,
        "errors": [],
    }


def adapt_emailfinder(raw_path: str | Path, run_id: str, node_id: str) -> dict:
    raw = json.loads(Path(raw_path).read_text(encoding="utf-8"))
    domain = raw.get("domain", "")
    contacts = [_email_contact_candidate(email, domain, run_id, source="emailfinder") for email in raw.get("emails", [])]
    signals = [_email_pattern_signal(pattern, run_id, index, source="emailfinder") for index, pattern in enumerate(raw.get("emailPatterns", []), start=1)]
    evidence = [_emailfinder_evidence(item, run_id, index) for index, item in enumerate(raw.get("evidence", []), start=1)]

    return {
        "schemaVersion": SCHEMA_VERSION,
        "runId": run_id,
        "nodeId": node_id,
        "toolName": "emailfinder",
        "status": "SUCCESS",
        "candidates": {
            "companies": [],
            "people": [],
            "contacts": contacts,
        },
        "signals": signals,
        "evidence": evidence,
        "errors": [],
    }


def adapt_crosslinked(raw_path: str | Path, run_id: str, node_id: str) -> dict:
    raw = json.loads(Path(raw_path).read_text(encoding="utf-8"))
    people = [_person_candidate(person, run_id) for person in raw.get("people", [])]
    signals = [_crosslinked_pattern_signal(person, run_id, index) for index, person in enumerate(raw.get("people", []), start=1)]
    evidence = [_crosslinked_evidence(item, run_id, index) for index, item in enumerate(raw.get("evidence", []), start=1)]

    return {
        "schemaVersion": SCHEMA_VERSION,
        "runId": run_id,
        "nodeId": node_id,
        "toolName": "crosslinked",
        "status": "SUCCESS",
        "candidates": {
            "companies": [],
            "people": people,
            "contacts": [],
        },
        "signals": signals,
        "evidence": evidence,
        "errors": [],
    }
