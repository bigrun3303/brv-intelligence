from __future__ import annotations

from pathlib import Path

import phonenumbers
from phonenumbers import carrier, geocoder, PhoneNumberType, PhoneNumberFormat


def parse_and_validate(phone: str, region: str | None = None) -> dict:
    try:
        parsed = phonenumbers.parse(phone, region)
        valid = phonenumbers.is_valid_number(parsed)
        country_code = phonenumbers.region_code_for_number(parsed)
        e164 = phonenumbers.format_number(parsed, PhoneNumberFormat.E164)
        return {
            "valid": valid,
            "countryCode": country_code,
            "e164": e164,
            "error": None if valid else "Number is not valid",
        }
    except phonenumbers.NumberParseException as e:
        return {
            "valid": False,
            "countryCode": None,
            "e164": phone,
            "error": str(e),
        }


def detect_carrier(phone: str, region: str | None = None) -> str:
    try:
        parsed = phonenumbers.parse(phone, region)
        car = carrier.name_for_number(parsed, "en")
        return car if car else "unknown"
    except phonenumbers.NumberParseException:
        return "unknown"


def detect_line_type(phone: str, region: str | None = None) -> str:
    try:
        parsed = phonenumbers.parse(phone, region)
        if not phonenumbers.is_valid_number(parsed):
            return "UNKNOWN"
        nt = phonenumbers.number_type(parsed)
        mapping = {
            PhoneNumberType.MOBILE: "MOBILE",
            PhoneNumberType.FIXED_LINE: "FIXED_LINE",
            PhoneNumberType.FIXED_LINE_OR_MOBILE: "FIXED_OR_MOBILE",
            PhoneNumberType.VOIP: "VOIP",
            PhoneNumberType.TOLL_FREE: "TOLL_FREE",
            PhoneNumberType.PREMIUM_RATE: "PREMIUM_RATE",
            PhoneNumberType.SHARED_COST: "SHARED_COST",
            PhoneNumberType.PERSONAL_NUMBER: "PERSONAL_NUMBER",
            PhoneNumberType.PAGER: "PAGER",
            PhoneNumberType.UAN: "UAN",
        }
        return mapping.get(nt, "OTHER")
    except phonenumbers.NumberParseException:
        return "UNKNOWN"


# WhatsApp-compatible requires mobile line type and not in a region where WhatsApp is blocked
_WHATSAPP_BLOCKED_REGIONS = {"CN", "KP", "IR", "SY", "CU"}


def is_whatsapp_compatible(phone: str, region: str | None = None) -> bool:
    line_type = detect_line_type(phone, region)
    if line_type not in ("MOBILE", "FIXED_OR_MOBILE"):
        return False
    result = parse_and_validate(phone, region)
    country = result.get("countryCode")
    if country in _WHATSAPP_BLOCKED_REGIONS:
        return False
    return True


def format_e164(phone: str, region: str | None = None) -> str | None:
    try:
        parsed = phonenumbers.parse(phone, region)
        if not phonenumbers.is_valid_number(parsed):
            return None
        return phonenumbers.format_number(parsed, PhoneNumberFormat.E164)
    except phonenumbers.NumberParseException:
        return None


def red_flag_check(phone: str, region: str | None = None) -> list[str]:
    flags: list[str] = []
    result = parse_and_validate(phone, region)
    if not result["valid"]:
        flags.append("PHONE_INVALID_FORMAT")
        return flags

    country = result.get("countryCode")

    # China
    if country == "CN":
        flags.append("RED_FLAG_CHINA_PHONE_+86")

    # India
    if country == "IN":
        flags.append("RED_FLAG_INDIA_PHONE_+91")

    # High-risk: premium rate / pager / shared cost
    line_type = detect_line_type(phone, region)
    if line_type in ("PREMIUM_RATE", "PAGER", "SHARED_COST"):
        flags.append(f"RED_FLAG_SUSPICIOUS_LINE_TYPE_{line_type}")

    return flags


def validate_phone(
    phone: str,
    region: str | None = None,
    phoneinfoga_bin: str | Path | None = None,
    run_phoneinfoga: bool = True,
    timeout: int = 120,
) -> dict:
    # phonenumbers part — always runs, free
    parsed = parse_and_validate(phone, region)
    carrier_name = detect_carrier(phone, region)
    line_type = detect_line_type(phone, region)
    whatsapp = is_whatsapp_compatible(phone, region)
    e164 = format_e164(phone, region) or phone
    flags = red_flag_check(phone, region)

    signals: list[dict] = []
    signals.append({
        "type": "PHONE_FORMAT_VALID",
        "result": "POSITIVE" if parsed["valid"] else "NEGATIVE",
        "source": "phonenumbers",
        "detail": parsed.get("error") if not parsed["valid"] else None,
    })
    if parsed["valid"]:
        signals.append({
            "type": "PHONE_COUNTRY_MATCH",
            "result": "POSITIVE",
            "source": "phonenumbers",
            "detail": parsed.get("countryCode"),
        })
        if carrier_name and carrier_name != "unknown":
            signals.append({
                "type": "PHONE_CARRIER_FOUND",
                "result": "POSITIVE",
                "source": "phonenumbers",
                "detail": carrier_name,
            })
        signals.append({
            "type": "PHONE_LINE_TYPE",
            "result": line_type,
            "source": "phonenumbers",
            "detail": line_type,
        })
        signals.append({
            "type": "PHONE_WHATSAPP_COMPATIBLE",
            "result": "POSITIVE" if whatsapp else "NEGATIVE",
            "source": "phonenumbers",
        })

    dorks: list[str] = []
    pi_scan_ran = False
    evidence: list[dict] = []
    try:
        pi_bin = Path(phoneinfoga_bin) if phoneinfoga_bin else None
        if run_phoneinfoga and pi_bin and pi_bin.exists():
            import sys
            _src = Path(__file__).resolve().parent
            if str(_src) not in sys.path:
                sys.path.insert(0, str(_src))
            from phoneinfoga_runner import run_phoneinfoga_scan
            pi_result = run_phoneinfoga_scan(phone, Path(phoneinfoga_bin), timeout=timeout)
            pi_scan_ran = True
            dorks = pi_result.get("dorks", [])
            if dorks:
                evidence.append({
                    "source": "phoneinfoga",
                    "type": "GOOGLE_DORK_URLS",
                    "count": len(dorks),
                    "urls": dorks,
                })
    except Exception:
        pass

    evidence.append({
        "source": "phonenumbers",
        "type": "NUMBER_METADATA",
        "carrier": carrier_name,
        "lineType": line_type,
        "whatsappCompatible": whatsapp,
    })

    return {
        "phone": phone,
        "valid": parsed["valid"],
        "e164": e164,
        "country": parsed.get("countryCode"),
        "carrier": carrier_name,
        "lineType": line_type,
        "whatsappCompatible": whatsapp,
        "verificationSignals": signals,
        "dorks": dorks,
        "evidence": evidence,
        "redFlags": flags,
        "piScanRan": pi_scan_ran,
    }


def phone_to_adapter_output(validated: dict, run_id: str = "", node_id: str = "") -> dict:
    status = "SUCCESS" if validated["valid"] else "PARTIAL"
    errors: list[dict] = []
    if not validated["valid"]:
        errors.append({
            "code": "PHONE_INVALID",
            "message": f"Phone {validated['phone']} is not a valid number",
            "severity": "ERROR",
        })

    return {
        "schemaVersion": "BRV0.1.0",
        "runId": run_id,
        "nodeId": node_id,
        "toolName": "phone_validator",
        "status": status,
        "candidates": {
            "companies": [],
            "people": [],
            "contacts": [],
        },
        "signals": {
            "verificationSignals": [
                {
                    "signalId": f"phone_sig_{i}",
                    "type": s["type"],
                    "source": s["source"],
                    "result": s["result"],
                    "details": {"detail": s.get("detail")} if s.get("detail") else {},
                }
                for i, s in enumerate(validated["verificationSignals"])
            ],
            "redFlags": [
                {
                    "signalId": f"phone_rf_{i}",
                    "signalType": flag,
                    "source": "phone_validator",
                    "result": "NEGATIVE",
                    "details": {},
                }
                for i, flag in enumerate(validated["redFlags"])
            ],
            "emailPatterns": [],
            "targetFitSignals": [],
            "researchSummaries": [],
        },
        "evidence": validated["evidence"],
        "quality": {
            "resultCount": len(validated["verificationSignals"]) + len(validated["redFlags"]),
            "empty": False,
            "parserConfidence": 1.0,
            "noiseFlags": [],
            "warnings": [],
            "sanitizationApplied": False,
        },
        "errors": errors,
    }

