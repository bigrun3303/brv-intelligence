from __future__ import annotations


def _company_key(candidate: dict) -> str:
    domain = (candidate.get("domain") or "").strip().lower()
    if domain:
        return f"company:domain:{domain}"
    name = (candidate.get("name") or "").strip().lower()
    return f"company:name:{name}"


def merge_companies(candidates: list[dict]) -> list[dict]:
    grouped: dict[str, dict] = {}

    for candidate in candidates:
        key = _company_key(candidate)
        if key not in grouped:
            grouped[key] = {
                "entityType": "RESOLVED_COMPANY",
                "resolvedEntityKey": key,
                "name": candidate.get("name", ""),
                "domain": (candidate.get("domain") or "").strip().lower(),
                "website": candidate.get("website", ""),
                "country": candidate.get("country", ""),
                "candidateIds": [],
                "sources": [],
            }

        resolved = grouped[key]
        candidate_id = candidate.get("candidateId")
        source = candidate.get("source")
        if candidate_id and candidate_id not in resolved["candidateIds"]:
            resolved["candidateIds"].append(candidate_id)
        if source and source not in resolved["sources"]:
            resolved["sources"].append(source)

        if not resolved.get("name") and candidate.get("name"):
            resolved["name"] = candidate["name"]
        if not resolved.get("website") and candidate.get("website"):
            resolved["website"] = candidate["website"]
        if not resolved.get("country") and candidate.get("country"):
            resolved["country"] = candidate["country"]

    return list(grouped.values())


def _contact_key(candidate: dict) -> str:
    contact_type = (candidate.get("contactType") or "").strip().upper()
    value = (candidate.get("value") or "").strip()
    if contact_type == "EMAIL":
        return f"contact:email:{value.lower()}"
    if contact_type == "PHONE":
        return f"contact:phone:{value}"
    return f"contact:{contact_type.lower()}:{value.lower()}"


def _normalized_contact_value(candidate: dict) -> str:
    contact_type = (candidate.get("contactType") or "").strip().upper()
    value = (candidate.get("value") or "").strip()
    if contact_type == "EMAIL":
        return value.lower()
    return value


def merge_contacts(candidates: list[dict]) -> list[dict]:
    grouped: dict[str, dict] = {}

    for candidate in candidates:
        key = _contact_key(candidate)
        if key not in grouped:
            grouped[key] = {
                "entityType": "RESOLVED_CONTACT",
                "resolvedEntityKey": key,
                "contactType": (candidate.get("contactType") or "").strip().upper(),
                "value": _normalized_contact_value(candidate),
                "scope": candidate.get("scope", ""),
                "candidateIds": [],
                "sources": [],
            }

        resolved = grouped[key]
        candidate_id = candidate.get("candidateId")
        source = candidate.get("source")
        if candidate_id and candidate_id not in resolved["candidateIds"]:
            resolved["candidateIds"].append(candidate_id)
        if source and source not in resolved["sources"]:
            resolved["sources"].append(source)
        if not resolved.get("scope") and candidate.get("scope"):
            resolved["scope"] = candidate["scope"]

    return list(grouped.values())


def _normalize_key_part(value: str) -> str:
    return "_".join((value or "").strip().lower().split())


def _person_key(candidate: dict) -> str:
    name = _normalize_key_part(candidate.get("name", ""))
    company = _normalize_key_part(candidate.get("company", ""))
    return f"person:{name}:{company}"


def merge_people(candidates: list[dict]) -> list[dict]:
    grouped: dict[str, dict] = {}

    for candidate in candidates:
        key = _person_key(candidate)
        if key not in grouped:
            grouped[key] = {
                "entityType": "RESOLVED_PERSON",
                "resolvedEntityKey": key,
                "name": candidate.get("name", ""),
                "company": candidate.get("company", ""),
                "title": candidate.get("title", ""),
                "linkedinUrl": candidate.get("linkedinUrl", ""),
                "candidateIds": [],
                "sources": [],
            }

        resolved = grouped[key]
        candidate_id = candidate.get("candidateId")
        source = candidate.get("source")
        if candidate_id and candidate_id not in resolved["candidateIds"]:
            resolved["candidateIds"].append(candidate_id)
        if source and source not in resolved["sources"]:
            resolved["sources"].append(source)

        if not resolved.get("name") and candidate.get("name"):
            resolved["name"] = candidate["name"]
        if not resolved.get("company") and candidate.get("company"):
            resolved["company"] = candidate["company"]
        if not resolved.get("title") and candidate.get("title"):
            resolved["title"] = candidate["title"]
        if not resolved.get("linkedinUrl") and candidate.get("linkedinUrl"):
            resolved["linkedinUrl"] = candidate["linkedinUrl"]

    return list(grouped.values())
