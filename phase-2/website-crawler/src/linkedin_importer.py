from __future__ import annotations

import sys
from pathlib import Path

_src = Path(__file__).resolve().parent
if str(_src) not in sys.path:
    sys.path.insert(0, str(_src))

# Phase 3-A modules (mx-check)
_mx_src = Path("/home/agent/.hermes/BIGRUN/codelife/hermes/BRV/phase-2/mx-check/src")
if str(_mx_src) not in sys.path:
    sys.path.insert(0, str(_mx_src))

from email_pattern import learn_pattern, generate_email
from mx_check import mx_check


def extract_profile_info(profile_data: dict) -> dict:
    return {
        "name": profile_data.get("name", ""),
        "title": profile_data.get("title", ""),
        "linkedin_url": profile_data.get("linkedin_url", ""),
        "source": "linkedin_import",
    }


def generate_and_validate_email(person: dict, domain: str, known_emails: list[str]) -> dict:
    pattern = learn_pattern(known_emails)
    candidates = generate_email(person["name"], domain, pattern)
    mx_status = mx_check(domain, timeout=10)

    enriched = []
    for email in candidates.get("candidates", []):
        enriched.append({
            "email": email,
            "pattern": pattern["pattern"],
            "confidence": pattern["confidence"],
        })

    return {
        "email_candidates": enriched,
        "mx_exists": mx_status["mxExists"],
        "email_pattern": pattern,
    }


def import_pipeline(profile_data: dict, domain: str, known_emails: list[str]) -> dict:
    person = extract_profile_info(profile_data)
    email_result = generate_and_validate_email(person, domain, known_emails)

    return {
        "status": "success",
        "person": person,
        "domain": domain,
        "email_candidates": email_result["email_candidates"],
        "mx_exists": email_result["mx_exists"],
        "email_pattern": email_result["email_pattern"],
    }

# Alias for discoverability
import_profile = import_pipeline
