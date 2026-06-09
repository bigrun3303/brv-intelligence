import importlib.util
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
SRC = BASE / "src"
BIN = BASE / "phoneinfoga" / "phoneinfoga"


def load_module(module_name: str):
    path = SRC / f"{module_name}.py"
    if not path.exists():
        raise FileNotFoundError(f"missing module: {path}")
    spec = importlib.util.spec_from_file_location(module_name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_validate_phone_full_fusion_for_emsteel_landline():
    pv = load_module("phone_validator")
    result = pv.validate_phone("+97125511187", region="AE", phoneinfoga_bin=BIN)

    # phonenumbers part
    assert result["valid"] is True
    assert result["country"] == "AE"
    assert result["lineType"] == "FIXED_LINE"
    assert result["e164"] == "+97125511187"

    # PhoneInfoga part
    assert len(result["dorks"]) >= 20
    assert result["piScanRan"] is True

    # signals
    signal_types = {s["type"] for s in result["verificationSignals"]}
    assert "PHONE_FORMAT_VALID" in signal_types
    assert "PHONE_COUNTRY_MATCH" in signal_types
    assert "PHONE_LINE_TYPE" in signal_types

    # no red flags for UAE
    assert result["redFlags"] == []


def test_validate_phone_falls_back_gracefully_without_phoneinfoga():
    pv = load_module("phone_validator")
    result = pv.validate_phone(
        "+971501234567", region="AE",
        phoneinfoga_bin=Path("/nonexistent/phoneinfoga"),
    )

    assert result["valid"] is True
    assert result["carrier"] == "Etisalat"
    assert result["lineType"] == "MOBILE"
    assert result["piScanRan"] is False
    assert result["dorks"] == []


def test_validate_phone_detects_china_phone_as_red_flag():
    pv = load_module("phone_validator")
    result = pv.validate_phone("+8613800138000", region="CN", run_phoneinfoga=False)

    assert result["valid"] is True
    assert result["country"] == "CN"
    assert len(result["redFlags"]) >= 1
    assert any("+86" in f or "CHINA" in f for f in result["redFlags"])


def test_validate_phone_rejects_invalid_number():
    pv = load_module("phone_validator")
    result = pv.validate_phone("+1234", region=None, run_phoneinfoga=False)

    assert result["valid"] is False
    assert len(result["verificationSignals"]) == 1
    assert result["verificationSignals"][0]["type"] == "PHONE_FORMAT_VALID"
    assert result["verificationSignals"][0]["result"] == "NEGATIVE"
    assert any("invalid" in f.lower() for f in result["redFlags"])


def test_validate_phone_includes_whatsapp_signal_for_mobile():
    pv = load_module("phone_validator")
    result = pv.validate_phone("+971501234567", region="AE", run_phoneinfoga=False)

    signal_types = {s["type"] for s in result["verificationSignals"]}
    assert "PHONE_WHATSAPP_COMPATIBLE" in signal_types
    assert result["whatsappCompatible"] is True
