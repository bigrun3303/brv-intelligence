# Phone Validator — BRV Phone Verification Module

> **Phase 3-P1** — PhoneInfoga + phonenumbers fusion  
> **Status:** Complete (33/33 tests pass)  
> **Location:** `BRV/phase-2/phone-validator/`

---

## What This Is

A unified phone number verification module that combines:

| Component | Type | What It Provides |
|---|---|---|
| **phonenumbers** v9.0.31 | Python library (free, no API key) | Format validation, country match, carrier detection, line type, E.164 formatting, WhatsApp compatibility |
| **PhoneInfoga** v2.11.0 | Go binary (pre-built, subprocess) | Google dork URL generation (25+ per number) for OSINT footprinting |

---

## Quick Start

```bash
cd BRV/phase-2/phone-validator
source .venv/bin/activate

# Basic validation (phonenumbers only)
python -c "
from phone_validator import validate_phone
result = validate_phone('+971501234567', region='AE', run_phoneinfoga=False)
print(result['valid'], result['carrier'], result['lineType'])
"

# Full fusion with PhoneInfoga dork URLs
python -c "
from phone_validator import validate_phone
result = validate_phone('+97125511187', region='AE', phoneinfoga_bin='phoneinfoga/phoneinfoga')
print(result['valid'], len(result['dorks']), 'dork URLs generated')
"

# With BRV adapter output
python -c "
from phone_validator import validate_phone, phone_to_adapter_output
validated = validate_phone('+971501234567', region='AE', run_phoneinfoga=False)
output = phone_to_adapter_output(validated)
print(output['status'], len(output['signals']['verificationSignals']), 'signals')
"
```

---

## API

### `validate_phone(phone, region=None, phoneinfoga_bin=None, run_phoneinfoga=True, timeout=120)`

Combined validation using phonenumbers (always) and optionally PhoneInfoga.

**Returns:**
```json
{
  "phone": "+971501234567",
  "valid": true,
  "e164": "+971501234567",
  "country": "AE",
  "carrier": "Etisalat",
  "lineType": "MOBILE",
  "whatsappCompatible": true,
  "verificationSignals": [
    {"type": "PHONE_FORMAT_VALID", "result": "POSITIVE", "source": "phonenumbers"},
    {"type": "PHONE_COUNTRY_MATCH", "result": "POSITIVE", "source": "phonenumbers"},
    {"type": "PHONE_CARRIER_FOUND", "result": "POSITIVE", "source": "phonenumbers", "detail": "Etisalat"},
    {"type": "PHONE_LINE_TYPE", "result": "MOBILE", "source": "phonenumbers"},
    {"type": "PHONE_WHATSAPP_COMPATIBLE", "result": "POSITIVE", "source": "phonenumbers"}
  ],
  "dorks": ["https://www.google.com/search?q=..."],
  "evidence": [
    {"source": "phoneinfoga", "type": "GOOGLE_DORK_URLS", "count": 25},
    {"source": "phonenumbers", "type": "NUMBER_METADATA", "carrier": "Etisalat"}
  ],
  "redFlags": [],
  "piScanRan": true
}
```

### `phone_to_adapter_output(validated, run_id="", node_id="")`

Maps validate_phone() result into BRV AdapterOutput format.

---

## Utility Functions

| Function | Input | Output |
|---|---|---|
| `parse_and_validate(phone, region)` | "+971501234567", "AE" | `{valid: True, countryCode: "AE", e164: "+971501234567"}` |
| `detect_carrier(phone, region)` | "+971501234567", "AE" | `"Etisalat"` |
| `detect_line_type(phone, region)` | "+971501234567", "AE" | `"MOBILE"` |
| `is_whatsapp_compatible(phone, region)` | "+971501234567", "AE" | `True` |
| `format_e164(phone, region)` | "+971 50 123 4567", "AE" | `"+971501234567"` |
| `red_flag_check(phone, region)` | "+8613800138000", "CN" | `["RED_FLAG_CHINA_PHONE_+86"]` |

---

## Red Flags Detected

| Condition | Flag |
|---|---|
| China phone (+86) | `RED_FLAG_CHINA_PHONE_+86` |
| India phone (+91) | `RED_FLAG_INDIA_PHONE_+91` |
| Invalid format | `PHONE_INVALID_FORMAT` |
| Suspicious line type | `RED_FLAG_SUSPICIOUS_LINE_TYPE_<TYPE>` |

---

## Test Coverage

33 tests across 4 test files:

| Test File | Tests | Focus |
|---|---|---|
| `test_phonenumbers_basic.py` | 18 | 6 utility functions |
| `test_phoneinfoga_runner.py` | 4 | Go binary subprocess wrapper |
| `test_phone_validator_fusion.py` | 5 | validate_phone() fusion |
| `test_adapter_output.py` | 6 | BRV AdapterOutput mapping |

---

## Directory Structure

```text
phone-validator/
├── .venv/                          # Isolated Python environment
├── src/
│   ├── phone_validator.py           # Main module (7 functions)
│   └── phoneinfoga_runner.py        # PhoneInfoga subprocess wrapper
├── tests/
│   ├── test_phonenumbers_basic.py   # 18 tests
│   ├── test_phoneinfoga_runner.py   # 4 tests
│   ├── test_phone_validator_fusion.py # 5 tests
│   └── test_adapter_output.py       # 6 tests
├── samples/
│   └── sample_phones.json           # Test phone samples
└── phoneinfoga/
    └── phoneinfoga                  # → Go binary symlink
```

---

## Boundaries

```text
✅ No login required
✅ No API key required
✅ No paid service
✅ No leads.db write
✅ No URL Manager modification
✅ No stealth browser
✅ Both source tools preserved unmodified
```
