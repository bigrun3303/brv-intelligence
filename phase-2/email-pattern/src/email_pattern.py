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


_PATTERN_FALLBACK_ORDER = ["first.last", "flast", "firstlast", "first", "last.first"]


def _candidate_for_pattern(first_name: str, last_name: str, domain: str, pattern_name: str) -> str | None:
    if pattern_name == "first.last":
        return f"{first_name}.{last_name}@{domain}"
    if pattern_name == "flast":
        return f"{first_name[0]}{last_name}@{domain}"
    if pattern_name == "firstlast":
        return f"{first_name}{last_name}@{domain}"
    if pattern_name == "first.l":
        return f"{first_name}.{last_name[0]}@{domain}"
    if pattern_name == "first":
        return f"{first_name}@{domain}"
    if pattern_name == "last.first":
        return f"{last_name}.{first_name}@{domain}"
    return None


def generate_email(name: str, domain: str, pattern: dict) -> dict:
    if pattern["pattern"] == "unknown" or pattern["confidence"] == 0.0:
        return {"candidates": [], "domain": domain}

    parts = name.strip().lower().split()
    if len(parts) < 2:
        return {"candidates": [], "domain": domain}

    first_name = parts[0]
    last_name = parts[-1]
    candidates = []
    pattern_name = pattern["pattern"]
    failure_count = int(pattern.get("failure_count", 0) or 0)
    pattern_names = [pattern_name]
    if failure_count >= 3:
        pattern_names = [p for p in _PATTERN_FALLBACK_ORDER if p != pattern_name]

    for candidate_pattern in pattern_names:
        candidate = _candidate_for_pattern(first_name, last_name, domain, candidate_pattern)
        if candidate:
            candidates.append(candidate)

    return {"candidates": candidates, "domain": domain}
