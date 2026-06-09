from __future__ import annotations

import re
from bs4 import BeautifulSoup

_EMAIL_RE = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")
_PHONE_RE = re.compile(r"\+?\d{1,3}[\s-]?\d{1,4}[\s-]?\d{3,4}[\s-]?\d{3,4}")
_INTERNATIONAL_PHONE_RE = re.compile(r"\+\d{1,3}[\s-]?\d[\d\s-]{5,}\d")

_SOCIAL_PLATFORMS = {
    "linkedin.com": "linkedin",
    "facebook.com": "facebook",
    "twitter.com": "twitter",
    "x.com": "twitter",
    "instagram.com": "instagram",
    "youtube.com": "youtube",
}


def _extract_domain(email: str) -> str:
    return email.split("@")[-1].lower()


def extract_emails(html: str, domain: str | None = None) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []

    for match in _EMAIL_RE.finditer(html):
        email = match.group(0).strip().lower().rstrip(".")
        if email not in seen:
            seen.add(email)
            if domain is None or _extract_domain(email) == domain.lower():
                result.append(email)

    return result


def _normalize_phone(phone: str) -> str:
    digits = re.sub(r"[^\d+]", "", phone)
    if digits.startswith("+"):
        return digits
    if len(digits) >= 10:
        return "+" + digits
    return phone.strip()


def extract_phones(html: str) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []

    for match in _INTERNATIONAL_PHONE_RE.finditer(html):
        normalized = _normalize_phone(match.group(0))
        digits_only = re.sub(r"\D", "", normalized)
        if digits_only not in seen:
            seen.add(digits_only)
            result.append(normalized)

    return result


def extract_socials(html: str) -> list[dict]:
    soup = BeautifulSoup(html, "html.parser")
    seen: set[str] = set()
    result: list[dict] = []

    for link in soup.find_all("a", href=True):
        href = link.get("href", "")
        for domain_key, platform_name in _SOCIAL_PLATFORMS.items():
            if domain_key in href.lower() and href not in seen:
                seen.add(href)
                result.append({"platform": platform_name, "url": href})
                break

    return result


def extract_meta(html: str) -> dict:
    soup = BeautifulSoup(html, "html.parser")

    title = soup.title.string.strip() if soup.title and soup.title.string else None
    description = None
    site_name = None

    for meta in soup.find_all("meta"):
        name = (meta.get("name") or meta.get("property") or "").lower()
        content = meta.get("content", "")
        if name in ("description", "og:description") and not description:
            description = content.strip()
        if name == "og:site_name" and not site_name:
            site_name = content.strip()

    h1_tag = soup.find("h1")
    h1 = h1_tag.get_text(strip=True) if h1_tag else None

    return {
        "title": title,
        "description": description or site_name,
        "h1": h1,
        "site_name": site_name,
    }
