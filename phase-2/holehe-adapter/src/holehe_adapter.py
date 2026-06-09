from __future__ import annotations

import re
import subprocess
from pathlib import Path

_PLUS_RE = re.compile(r"^\[\+\]\s+(.+)$")
_MINUS_RE = re.compile(r"^\[-\]\s+(.+)$")
_RATE_RE = re.compile(r"^\[x\]\s+(.+)$")
_ERROR_RE = re.compile(r"^\[!\]\s+(.+)$")


def parse_holehe_stdout(stdout: str) -> dict:
    registered = []
    checked = 0

    for line in stdout.splitlines():
        stripped = line.strip()
        m = _PLUS_RE.match(stripped)
        if m:
            platform = m.group(1).strip()
            # Skip legend line: "Email used, [-] Email not used..."
            if "Email used" in platform or "Email not used" in platform:
                continue
            registered.append(platform)
            checked += 1
            continue

        if _MINUS_RE.match(line.strip()) or _RATE_RE.match(line.strip()) or _ERROR_RE.match(line.strip()):
            checked += 1

    return {
        "registered": registered,
        "registeredCount": len(registered),
        "checkedCount": checked,
    }


def holehe_to_verification_signal(parsed: dict, email: str) -> dict:
    return {
        "signalType": "EMAIL_ACTIVITY",
        "source": "holehe",
        "targetEmail": email,
        "result": "POSITIVE" if parsed["registeredCount"] > 0 else "NEGATIVE",
        "platforms": parsed["registered"],
        "platformCount": parsed["registeredCount"],
        "checkedCount": parsed["checkedCount"],
    }
