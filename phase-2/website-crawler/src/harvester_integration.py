from __future__ import annotations

import re
import sys
from pathlib import Path

_src = Path(__file__).resolve().parent
if str(_src) not in sys.path:
    sys.path.insert(0, str(_src))

from crawler import fetch_page, RateLimiter
from parser import extract_emails, extract_phones, extract_socials, extract_meta

_HOST_SECTION_RE = re.compile(r"\[\*\] Hosts found: \d+\s*\n-+\s*\n(.+?)(?:\n\n|\Z)", re.DOTALL)
_URL_SECTION_RE = re.compile(r"\[\*\] Interesting Urls? found: \d+\s*\n-+\s*\n(.+?)(?:\n\n|\Z)", re.DOTALL)
_IP_SECTION_RE = re.compile(r"\[\*\] IPs? found: \d+\s*\n-+\s*\n(.+?)(?:\n\n|\Z)", re.DOTALL)
_DOMAIN_RE = re.compile(r"\[\*\] Target: (\S+)")


def parse_harvester_stdout(stdout: str) -> dict:
    hosts = []
    urls = []
    ips = []
    domain = ""

    domain_match = _DOMAIN_RE.search(stdout)
    if domain_match:
        domain = domain_match.group(1).strip()

    host_match = _HOST_SECTION_RE.search(stdout)
    if host_match:
        hosts = [line.strip() for line in host_match.group(1).splitlines() if line.strip() and not line.strip().startswith("[")]

    url_match = _URL_SECTION_RE.search(stdout)
    if url_match:
        urls = [line.strip() for line in url_match.group(1).splitlines() if line.strip() and not line.strip().startswith("[")]

    ip_match = _IP_SECTION_RE.search(stdout)
    if ip_match:
        ips = [line.strip() for line in ip_match.group(1).splitlines() if line.strip() and not line.strip().startswith("[")]

    return {"hosts": hosts, "urls": urls, "ips": ips, "domain": domain}


def hosts_to_urls(hosts: list[str]) -> list[str]:
    urls = []
    for host in hosts:
        host = host.strip()
        if not host.startswith("http"):
            host = "https://" + host
        if host not in urls:
            urls.append(host)
    return urls


def batch_scan_summary(harvester_stdout: str, max_pages: int = 5, timeout: int = 15) -> dict:
    parsed = parse_harvester_stdout(harvester_stdout)
    urls = hosts_to_urls(parsed["hosts"])
    if parsed["urls"]:
        for u in parsed["urls"]:
            if u not in urls:
                urls.append(u)

    rl = RateLimiter()
    all_emails: set[str] = set()
    all_phones: set[str] = set()
    all_socials: list[dict] = []
    pages_attempted = 0
    errors = []

    for url in urls[:max_pages]:
        domain_part = parsed["domain"] or url.split("//")[-1].split("/")[0]
        rl.wait(domain_part)
        page = fetch_page(url, timeout=timeout)
        pages_attempted += 1

        if page["error"]:
            errors.append({"url": url, "error": page["error"]})
            continue

        for email in extract_emails(page["html"], domain=domain_part):
            all_emails.add(email)
        for phone in extract_phones(page["html"]):
            all_phones.add(phone)
        all_socials.extend(extract_socials(page["html"]))

    # Dedup socials
    seen_socials: set[str] = set()
    deduped_socials = []
    for s in all_socials:
        if s["url"] not in seen_socials:
            seen_socials.add(s["url"])
            deduped_socials.append(s)

    return {
        "domain": parsed["domain"],
        "hostsFound": len(parsed["hosts"]),
        "urlsFound": len(parsed["urls"]),
        "ipsFound": len(parsed["ips"]),
        "pagesAttempted": pages_attempted,
        "totalEmails": len(all_emails),
        "emails": sorted(all_emails),
        "totalPhones": len(all_phones),
        "phones": sorted(all_phones),
        "totalSocials": len(deduped_socials),
        "socials": deduped_socials,
        "errors": errors,
    }
