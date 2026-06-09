from __future__ import annotations

import re

_GENERIC_PREFIXES = {"info", "sales", "contact", "support", "admin", "office", "hello", "enquiry", "marketing", "procurement", "purchasing", "import", "export", "hr", "careers", "jobs", "webmaster", "postmaster", "noreply", "no-reply"}

_KNOWN_PATTERNS = [
    ("first.last", re.compile(r"^([a-z]+)\.([a-z]+)@")),
    ("flast", re.compile(r"^([a-z])([a-z]+)@")),
    ("firstlast", re.compile(r"^([a-z]+)([a-z]+)@")),
    ("first.l", re.compile(r"^([a-z]+)\.([a-z])@")),
    ("first", re.compile(r"^([a-z]+)@")),
]


def _is_generic(local_part: str) -> bool:
    return local_part.lower().strip() in _GENERIC_PREFIXES


def _is_person_email(local_part: str) -> bool:
    """A person email has at least 2 chars and isn't generic."""
    return not _is_generic(local_part) and len(local_part) >= 2


def learn_pattern(known_emails: list[str]) -> dict:
    if not known_emails:
        return {"pattern": "unknown", "confidence": 0.0, "examples": []}

    personal = [e for e in known_emails if _is_person_email(e.split("@")[0])]
    if not personal:
        return {"pattern": "unknown", "confidence": 0.0, "examples": known_emails[:5]}

    patterns_found: dict[str, int] = {}
    for email in personal:
        local = email.split("@")[0].lower() + "@"
        for pattern_name, regex in _KNOWN_PATTERNS:
            if regex.match(local):
                patterns_found[pattern_name] = patterns_found.get(pattern_name, 0) + 1
                break

    if not patterns_found:
        return {"pattern": "unknown", "confidence": 0.0, "examples": personal[:5]}

    best = max(patterns_found, key=patterns_found.get)
    confidence = patterns_found[best] / len(personal)
    return {
        "pattern": best,
        "confidence": round(confidence, 2),
        "examples": personal[:5],
    }


def generate_email(name: str, domain: str, pattern: dict) -> dict:
    if pattern["pattern"] == "unknown" or pattern["confidence"] == 0.0:
        return {"candidates": [], "domain": domain}

    parts = name.strip().lower().split()
    if len(parts) < 2:
        return {"candidates": [], "domain": domain}

    first_name = parts[0]
    last_name = parts[-1]
    candidates = []

    if pattern["pattern"] == "first.last":
        candidates.append(f"{first_name}.{last_name}@{domain}")
    elif pattern["pattern"] == "flast":
        candidates.append(f"{first_name[0]}{last_name}@{domain}")
    elif pattern["pattern"] == "firstlast":
        candidates.append(f"{first_name}{last_name}@{domain}")
    elif pattern["pattern"] == "first.l":
        candidates.append(f"{first_name}.{last_name[0]}@{domain}")
    elif pattern["pattern"] == "first":
        candidates.append(f"{first_name}@{domain}")

    return {"candidates": candidates, "domain": domain}
