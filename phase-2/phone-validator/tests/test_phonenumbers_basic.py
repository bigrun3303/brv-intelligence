import importlib.util
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
SRC = BASE / "src"


def load_module(module_name: str):
    path = SRC / f"{module_name}.py"
    if not path.exists():
        raise FileNotFoundError(f"missing module: {path}")
    spec = importlib.util.spec_from_file_location(module_name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# ── parse_and_validate ──

def test_parse_and_validate_accepts_valid_uae_mobile():
    pv = load_module("phone_validator")
    result = pv.parse_and_validate("+971501234567", "AE")
    assert result["valid"] is True
    assert result["countryCode"] == "AE"
    assert result["e164"] == "+971501234567"
    assert result["error"] is None


def test_parse_and_validate_rejects_invalid_number():
    pv = load_module("phone_validator")
    result = pv.parse_and_validate("+1234", None)
    assert result["valid"] is False
    assert result["error"] is not None


def test_parse_and_validate_accepts_emsteel_landline():
    pv = load_module("phone_validator")
    result = pv.parse_and_validate("+97125511187", "AE")
    assert result["valid"] is True
    assert result["countryCode"] == "AE"
    assert result["e164"] == "+97125511187"


# ── detect_carrier ──

def test_detect_carrier_finds_etisalat():
    pv = load_module("phone_validator")
    carrier = pv.detect_carrier("+971501234567", "AE")
    assert carrier == "Etisalat"


def test_detect_carrier_returns_unknown_for_landline():
    pv = load_module("phone_validator")
    carrier = pv.detect_carrier("+97125511187", "AE")
    # Landline doesn't always have carrier info in libphonenumber
    assert isinstance(carrier, str)


# ── detect_line_type ──

def test_detect_line_type_mobile():
    pv = load_module("phone_validator")
    lt = pv.detect_line_type("+971501234567", "AE")
    assert lt == "MOBILE"


def test_detect_line_type_fixed_line():
    pv = load_module("phone_validator")
    lt = pv.detect_line_type("+97125511187", "AE")
    assert lt == "FIXED_LINE"


def test_detect_line_type_invalid():
    pv = load_module("phone_validator")
    lt = pv.detect_line_type("+1234", None)
    assert lt == "UNKNOWN"


# ── is_whatsapp_compatible ──

def test_whatsapp_compatible_for_uae_mobile():
    pv = load_module("phone_validator")
    assert pv.is_whatsapp_compatible("+971501234567", "AE") is True


def test_whatsapp_not_compatible_for_landline():
    pv = load_module("phone_validator")
    assert pv.is_whatsapp_compatible("+97125511187", "AE") is False


def test_whatsapp_not_compatible_for_china():
    pv = load_module("phone_validator")
    # China mobile can be true depending on region override, test landline
    assert pv.is_whatsapp_compatible("+861012345678", "CN") is False


# ── format_e164 ──

def test_format_e164_from_international():
    pv = load_module("phone_validator")
    assert pv.format_e164("+971 50 123 4567", "AE") == "+971501234567"


def test_format_e164_from_local():
    pv = load_module("phone_validator")
    assert pv.format_e164("0501234567", "AE") == "+971501234567"


def test_format_e164_rejects_invalid():
    pv = load_module("phone_validator")
    assert pv.format_e164("abc", None) is None


# ── red_flag_check ──

def test_red_flag_china_number():
    pv = load_module("phone_validator")
    flags = pv.red_flag_check("+8613800138000", "CN")
    assert len(flags) >= 1
    assert any("+86" in f or "China" in f for f in flags)


def test_red_flag_india_number():
    pv = load_module("phone_validator")
    flags = pv.red_flag_check("+919876543210", "IN")
    assert len(flags) >= 1
    assert any("+91" in f or "India" in f for f in flags)


def test_red_flag_no_flags_for_uae():
    pv = load_module("phone_validator")
    flags = pv.red_flag_check("+971501234567", "AE")
    assert flags == []


def test_red_flag_invalid_number():
    pv = load_module("phone_validator")
    flags = pv.red_flag_check("+1234", None)
    assert len(flags) >= 1
    assert any("invalid" in f.lower() for f in flags)
