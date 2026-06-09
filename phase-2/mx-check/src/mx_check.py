from __future__ import annotations

import smtplib
import socket
import subprocess
import time


def _result(domain: str, mx_exists: bool, mx_records: list[str], check_method: str, error: str | None, started: float) -> dict:
    return {
        "mxExists": mx_exists,
        "mxRecords": mx_records,
        "domain": domain,
        "checkMethod": check_method,
        "error": error,
        "elapsedSeconds": round(max(0, time.time() - started), 3),
    }


def mx_check(domain: str, timeout: int = 10) -> dict:
    started = time.time()

    try:
        proc = subprocess.run(
            ["dig", "+short", "MX", domain],
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        records = [line.strip() for line in proc.stdout.splitlines() if line.strip()]
        if records:
            return _result(domain, True, records, "dig", None, started)
    except (FileNotFoundError, subprocess.TimeoutExpired, OSError):
        pass

    old_timeout = socket.getdefaulttimeout()

    try:
        socket.setdefaulttimeout(min(timeout, 15))
        server = smtplib.SMTP()
        server.connect(domain)
        server.quit()
        return _result(domain, True, [], "smtp", None, started)
    except (socket.timeout, TimeoutError, OSError, smtplib.SMTPException):
        pass
    finally:
        socket.setdefaulttimeout(old_timeout)

    try:
        socket.setdefaulttimeout(min(timeout, 5))
        socket.getaddrinfo(domain, 25)
        return _result(domain, True, [], "socket", None, started)
    except (socket.gaierror, socket.timeout, TimeoutError, OSError):
        pass
    finally:
        socket.setdefaulttimeout(old_timeout)

    return _result(domain, False, [], "none", None, started)

# Alias for discoverability
check_mx = mx_check
