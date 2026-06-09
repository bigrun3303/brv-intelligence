from __future__ import annotations

import re
import subprocess
from pathlib import Path


def run_phoneinfoga_scan(phone: str, phoneinfoga_bin: Path, timeout: int = 120) -> dict:
    if not phoneinfoga_bin.exists() or not phoneinfoga_bin.is_file():
        return {
            "phone": phone,
            "exitCode": -1,
            "dorks": [],
            "countryDetected": False,
            "error": f"PhoneInfoga binary not found at {phoneinfoga_bin}",
            "rawStdout": "",
        }

    try:
        proc = subprocess.run(
            [str(phoneinfoga_bin), "scan", "-n", phone],
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        stdout = proc.stdout or ""
        dorks = capture_dork_urls(stdout)
        country_detected = "Results for" in stdout
        return {
            "phone": phone,
            "exitCode": proc.returncode,
            "dorks": dorks,
            "countryDetected": country_detected,
            "error": None if proc.returncode == 0 else f"Exit code {proc.returncode}",
            "rawStdout": stdout,
        }
    except subprocess.TimeoutExpired:
        return {
            "phone": phone,
            "exitCode": -1,
            "dorks": [],
            "countryDetected": False,
            "error": "PhoneInfoga scan timed out",
            "rawStdout": "",
        }
    except Exception as e:
        return {
            "phone": phone,
            "exitCode": -1,
            "dorks": [],
            "countryDetected": False,
            "error": str(e),
            "rawStdout": "",
        }


_DORK_URL_RE = re.compile(r"https?://[^\s]+google[^\s]*search[^\s]*")


def capture_dork_urls(text: str) -> list[str]:
    matches = _DORK_URL_RE.findall(text)
    seen: set[str] = set()
    unique: list[str] = []
    for url in matches:
        if url not in seen:
            seen.add(url)
            unique.append(url)
    return unique
