from __future__ import annotations


def _score_result(entity: dict, score: int, breakdown: dict[str, int]) -> dict:
    return {
        "entityType": entity.get("entityType", ""),
        "resolvedEntityKey": entity.get("resolvedEntityKey", ""),
        "score": score,
        "breakdown": breakdown,
    }


def score_company(company: dict) -> dict:
    breakdown = {
        "domain": 20 if company.get("domain") else 0,
        "website": 20 if company.get("website") else 0,
        "country": 10 if company.get("country") else 0,
        "sourceCount": 10 if len(company.get("sources", [])) >= 1 else 0,
    }
    return _score_result(company, sum(breakdown.values()), breakdown)


def _title_intent_score(title: str) -> int:
    title_lower = (title or "").lower()
    if "procurement" in title_lower:
        return 40
    if "purchasing" in title_lower or "purchase" in title_lower:
        return 40
    if "sourcing" in title_lower:
        return 35
    if "supply chain" in title_lower:
        return 35
    if "import" in title_lower:
        return 30
    return 0


def _seniority_score(title: str) -> int:
    title_lower = (title or "").lower()
    if "manager" in title_lower or "director" in title_lower:
        return 10
    return 0


def score_person(person: dict) -> dict:
    breakdown = {
        "titleIntent": _title_intent_score(person.get("title", "")),
        "seniority": _seniority_score(person.get("title", "")),
        "linkedinUrl": 10 if person.get("linkedinUrl") else 0,
        "sourceCount": 10 if len(person.get("sources", [])) > 1 else 0,
    }
    return _score_result(person, sum(breakdown.values()), breakdown)


def score_contact(contact: dict, company_domain: str = "") -> dict:
    contact_type = (contact.get("contactType") or "").upper()
    value = (contact.get("value") or "").lower()
    domain = (company_domain or "").lower()

    type_score = 20 if contact_type in {"EMAIL", "PHONE"} else 0
    domain_score = 0
    if contact_type == "EMAIL" and domain and value.endswith("@" + domain):
        domain_score = 20

    breakdown = {
        "type": type_score,
        "domainMatch": domain_score,
        "sourceCount": 10 if len(contact.get("sources", [])) > 1 else 0,
    }
    return _score_result(contact, sum(breakdown.values()), breakdown)
