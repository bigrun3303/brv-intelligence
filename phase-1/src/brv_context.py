from __future__ import annotations

from datetime import datetime, timezone
from urllib.parse import urlparse
import re

SCHEMA_VERSION = "BRV0.1.0"


def normalize_domain(raw: str | None) -> str:
    if not raw:
        return ""
    value = str(raw).strip()
    if not value:
        return ""
    if "://" not in value:
        value = "https://" + value
    parsed = urlparse(value)
    host = parsed.netloc or parsed.path.split("/", 1)[0]
    host = host.strip().lower()
    if host.startswith("www."):
        host = host[4:]
    return host


def _safe_id_part(value: object) -> str:
    text = str(value or "unknown").strip().lower()
    text = re.sub(r"[^a-z0-9]+", "_", text).strip("_")
    return text or "unknown"


def create_company_research_context(lead: dict) -> dict:
    company_name = lead.get("companyName") or lead.get("company_name") or ""
    website = lead.get("website") or ""
    domain = lead.get("domain") or normalize_domain(website)

    if not company_name and not website and not domain:
        raise ValueError("CONTEXT_INVALID: companyName, website, or domain is required")

    lead_id = lead.get("leadId") or lead.get("lead_id")
    domain = normalize_domain(domain or website)
    now = datetime.now(timezone.utc).isoformat()
    id_part = _safe_id_part(lead_id or company_name or domain)

    return {
        "schemaVersion": SCHEMA_VERSION,
        "contextId": f"ctx_{id_part}",
        "runId": f"run_{id_part}",
        "leadId": lead_id,
        "createdAt": now,
        "company": {
            "name": company_name,
            "website": website,
            "domain": domain,
            "country": lead.get("country") or "",
        },
        "businessContext": {
            "productContext": lead.get("productContext") or lead.get("product_context") or "",
            "targetRoleKeywords": lead.get("targetRoleKeywords") or [
                "procurement",
                "purchasing",
                "purchase",
                "sourcing",
                "supply chain",
                "import",
                "commercial",
                "managing director",
                "owner",
                "founder",
            ],
        },
        "policy": {
            "allowLoginRequiredTools": False,
            "allowPaidApis": False,
            "allowStealthBrowser": False,
        },
        "runtime": {
            "mode": "PHASE1_FIXTURE",
        },
    }
