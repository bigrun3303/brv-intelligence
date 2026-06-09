from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path
from bs4 import BeautifulSoup

BASE_ROLE_KEYWORDS = {
    "procurement",
    "purchasing",
    "sourcing",
    "supply chain",
    "import",
    "general manager",
    "operations",
    "project manager",
    "construction",
    "commercial",
}

REGION_ROLE_KEYWORDS = {
    "middle_east": {"مشتريات", "استيراد", "سلسلة التوريد"},
    "southeast_asia": {"procurement", "purchasing", "import", "supply chain"},
    "latin_america": {"compras", "importación", "importacao", "importação", "abastecimiento", "suprimentos"},
    "africa": {"achats", "importation", "approvisionnement", "procurement", "purchasing"},
    "central_asia": {"закупки", "импорт", "снабжение"},
}


@lru_cache(maxsize=1)
def _load_region_keywords() -> dict[str, set[str]]:
    config_path = Path(__file__).resolve().parents[3] / "config" / "region_profiles.json"
    if not config_path.exists():
        return REGION_ROLE_KEYWORDS
    data = json.loads(config_path.read_text(encoding="utf-8"))
    loaded = {region: set(values) for region, values in REGION_ROLE_KEYWORDS.items()}
    for region, profile in data.get("regions", {}).items():
        loaded.setdefault(region, set()).update(profile.get("role_keywords", []))
    return loaded

_NAME_RE = re.compile(r"\b([A-Z][a-z]+(?:[-'][A-Z][a-z]+)?\s+[A-Z][a-z]+(?:[-'][A-Z][a-z]+)?)\b")
_TITLE_BEFORE_NAME_RE = re.compile(
    r"\b((?:procurement|purchasing|sourcing|supply chain|import|commercial|operations|project|construction)\s+"
    r"(?:manager|director|head|lead|officer|executive))\s+"
    r"([A-Z][a-z]+(?:[-'][A-Z][a-z]+)?\s+[A-Z][a-z]+(?:[-'][A-Z][a-z]+)?)\b",
    re.IGNORECASE,
)


def _clean_text(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip()


def _title_case(value: str) -> str:
    return " ".join(part.capitalize() for part in value.split())


def _candidate_title(text: str) -> str | None:
    cleaned = _clean_text(text)
    if not cleaned:
        return None
    if role_match_score(cleaned) > 0:
        return cleaned
    return None


def role_match_score(title: str | None, regions: list[str] | None = None) -> float:
    if not title:
        return 0.0
    lower = title.lower()
    keywords = set(BASE_ROLE_KEYWORDS)
    region_keywords = _load_region_keywords()
    for region in regions or []:
        keywords.update(region_keywords.get(region, set()))
    return 1.0 if any(keyword.lower() in lower for keyword in keywords) else 0.0


def _add_person(result: list[dict], seen: set[tuple[str, str]], name: str, title: str, source_url: str, snippet: str) -> None:
    name = _clean_text(name)
    title = _clean_text(title)
    key = (name.lower(), title.lower())
    if key in seen:
        return
    seen.add(key)
    result.append(
        {
            "name": name,
            "title": title,
            "sourceUrl": source_url,
            "snippet": _clean_text(snippet),
            "roleMatch": role_match_score(title),
        }
    )


def _extract_card_people(soup: BeautifulSoup, source_url: str, result: list[dict], seen: set[tuple[str, str]]) -> None:
    for heading in soup.find_all(["h2", "h3", "h4"]):
        name = _clean_text(heading.get_text(" "))
        if not _NAME_RE.fullmatch(name):
            continue
        container = heading.find_parent(["div", "li", "article", "section"]) or heading.parent
        if container is None:
            continue
        title = None
        for candidate in container.find_all(["p", "span", "small"]):
            title = _candidate_title(candidate.get_text(" "))
            if title:
                break
        if title:
            _add_person(result, seen, name, title, source_url, container.get_text(" "))


def _extract_sentence_people(soup: BeautifulSoup, source_url: str, result: list[dict], seen: set[tuple[str, str]]) -> None:
    for text in soup.find_all(string=True):
        sentence = _clean_text(str(text))
        if len(sentence) < 12:
            continue
        for match in _TITLE_BEFORE_NAME_RE.finditer(sentence):
            _add_person(result, seen, match.group(2), _title_case(match.group(1)), source_url, sentence)


def extract_people(html: str, source_url: str) -> list[dict]:
    soup = BeautifulSoup(html, "html.parser")
    result: list[dict] = []
    seen: set[tuple[str, str]] = set()
    _extract_card_people(soup, source_url, result, seen)
    _extract_sentence_people(soup, source_url, result, seen)
    return result
