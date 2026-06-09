from __future__ import annotations

import time
import requests


class RateLimiter:
    def __init__(self, min_delay: float = 3.0, same_domain_cooldown: float = 10.0):
        self._min_delay = min_delay
        self._same_domain_cooldown = same_domain_cooldown
        self._last_request: dict[str, float] = {}
        self._last_any_request = 0.0

    def wait(self, domain: str) -> float:
        now = time.time()
        waited = 0.0

        # same domain cooldown
        if domain in self._last_request:
            since_same = now - self._last_request[domain]
            if since_same < self._same_domain_cooldown:
                delay = self._same_domain_cooldown - since_same
                time.sleep(delay)
                waited += delay
                now = time.time()

        # minimum delay between any two requests
        since_any = now - self._last_any_request
        if since_any < self._min_delay:
            delay = self._min_delay - since_any
            time.sleep(delay)
            waited += delay
            now = time.time()

        self._last_request[domain] = now
        self._last_any_request = now
        return round(waited, 3)


def fetch_page(url: str, timeout: int = 15) -> dict:
    try:
        resp = requests.get(url, timeout=timeout, headers={"User-Agent": "BRV-WebsiteCrawler/1.0"})
        resp.raise_for_status()
        return {
            "statusCode": resp.status_code,
            "html": resp.text,
            "url": url,
            "error": None,
        }
    except Exception as e:
        return {
            "statusCode": 0,
            "html": "",
            "url": url,
            "error": str(e),
        }
