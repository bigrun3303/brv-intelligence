from __future__ import annotations

import re

_NEWS_HOST_PATTERNS = ["news", "media", "press", "blog", "articles", "updates", "insights"]

_NOT_A_NAME = {
    "the", "this", "that", "with", "from", "will", "have", "been", "also", "into",
    "new", "for", "and", "not", "its", "has", "had", "was", "are", "our", "his",
    "her", "their", "about", "after", "over", "under", "more", "said", "year",
    "years", "group", "today", "would", "could", "should", "being", "were", "they",
    "them", "than", "then", "when", "what", "appoints", "appointed", "promoted",
    "named", "announced", "joins", "welcomes", "hired", "procurement", "director",
    "supply", "chain", "manager", "effective", "immediately", "experience", "steel",
    "brings", "appointment", "directors", "managers",
}

# Match: "David Brown" or "Sarah Ali" — two capitalized words
# But exclude words in the NOT_A_NAME set
_NAME_RE = re.compile(r"\b([A-Z][a-z]{2,})\s+([A-Z][a-z]{2,})\b")

_JOB_TITLE_PATTERNS = [
    "director", "manager", "president", "officer", "head", "lead",
    "chief", "chair", "vp", "supervisor", "coordinator", "specialist",
]


def _is_person_name(first: str, last: str) -> bool:
    return (
        first.lower() not in _NOT_A_NAME
        and last.lower() not in _NOT_A_NAME
        and first.lower() not in _JOB_TITLE_PATTERNS
        and last.lower() not in _JOB_TITLE_PATTERNS
    )


def _find_title_around(html: str, name: str, start_idx: int) -> str:
    window = html[max(0, start_idx - 300): start_idx + 300].lower()
    # strip HTML tags
    window = re.sub(r'<[^>]+>', ' ', window)
    window = ' '.join(window.split())
    name_lower = name.lower()

    for pattern in [
        rf"{re.escape(name_lower)}\s+(?:as|is|was)\s+(?:the\s+)?([^,.]+)",
        rf"(?:appoints?|promotes?|names?|announces?)\s+{re.escape(name_lower)}\s+(?:as|to)\s+(?:the\s+)?([^,.]+)",
        rf"(?:appointed|promoted|named|announced)\s+{re.escape(name_lower)}\s+(?:as|to)\s+(?:the\s+)?([^,.]+)",
    ]:
        m = re.search(pattern, window)
        if m:
            return m.group(1).strip()
    return ""


def filter_news_hosts(hosts: list[str]) -> list[str]:
    result = []
    for host in hosts:
        host_lower = host.lower()
        for pattern in _NEWS_HOST_PATTERNS:
            if pattern in host_lower.split(".")[0]:
                result.append(host)
                break
    return result


def extract_people_from_news(html: str) -> list[dict]:
    people: list[dict] = []
    seen: set[str] = set()

    for match in _NAME_RE.finditer(html):
        first = match.group(1)
        last = match.group(2)
        full_name = f"{first} {last}"

        if not _is_person_name(first, last):
            continue
        if full_name in seen:
            continue

        seen.add(full_name)
        title = _find_title_around(html, full_name, match.start())
        people.append({"name": full_name, "title": title, "source": "website_news"})

    return people


def news_scan_summary(hosts: list[str], news_html_map: dict[str, str]) -> dict:
    news_hosts = filter_news_hosts(hosts)
    all_people: list[dict] = []
    hosts_scanned = 0

    for host in news_hosts:
        if host in news_html_map:
            hosts_scanned += 1
            people = extract_people_from_news(news_html_map[host])
            for p in people:
                if p["name"] not in {x["name"] for x in all_people}:
                    all_people.append(p)

    return {
        "hostsScanned": hosts_scanned,
        "newsHostsFound": len(news_hosts),
        "totalPeopleFound": len(all_people),
        "people": all_people,
    }
