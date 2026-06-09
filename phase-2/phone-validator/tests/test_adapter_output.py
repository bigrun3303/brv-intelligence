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


def validated_emsteel():
    pv = load_module("phone_validator")
    return pv.validate_phone("+97125511187", region="AE", phoneinfoga_bin=BIN)


def validated_uae_mobile():
    pv = load_module("phone_validator")
    return pv.validate_phone("+971501234567", region="AE", run_phoneinfoga=False)


def validated_china():
    pv = load_module("phone_validator")
    return pv.validate_phone("+8613800138000", region="CN", run_phoneinfoga=False)


def test_adapter_output_has_required_top_level_fields():
    pv = load_module("phone_validator")
    validated = validated_emsteel()
    output = pv.phone_to_adapter_output(validated)

    assert output["schemaVersion"] == "BRV0.1.0"
    assert output["toolName"] == "phone_validator"
    assert output["status"] == "SUCCESS"
    assert "candidates" in output
    assert "signals" in output
    assert "evidence" in output
    assert "errors" in output


def test_adapter_output_contains_verification_signals():
    pv = load_module("phone_validator")
    output = pv.phone_to_adapter_output(validated_emsteel())

    signals = output["signals"]["verificationSignals"]
    signal_types = {s["type"] for s in signals}
    assert "PHONE_FORMAT_VALID" in signal_types
    assert "PHONE_COUNTRY_MATCH" in signal_types
    assert "PHONE_LINE_TYPE" in signal_types
    assert len(signals) >= 4


def test_adapter_output_flags_red_flags():
    pv = load_module("phone_validator")
    output = pv.phone_to_adapter_output(validated_china())

    flags = output["signals"]["redFlags"]
    assert len(flags) >= 1
    flag_texts = [f.get("signalType", "") for f in flags]
    assert any("+86" in t or "CHINA" in t for t in flag_texts)


def test_adapter_output_no_red_flags_for_uae():
    pv = load_module("phone_validator")
    output = pv.phone_to_adapter_output(validated_uae_mobile())

    assert output["signals"]["redFlags"] == []


def test_adapter_output_includes_evidence_from_both_sources():
    pv = load_module("phone_validator")
    output = pv.phone_to_adapter_output(validated_emsteel())

    evidence_sources = {e["source"] for e in output["evidence"]}
    assert "phonenumbers" in evidence_sources
    assert "phoneinfoga" in evidence_sources


def test_adapter_output_no_final_score_or_resolution():
    pv = load_module("phone_validator")
    output = pv.phone_to_adapter_output(validated_emsteel())

    forbidden = {"finalScore", "recommendation", "resolvedEntities", "resolvedEntityKey"}
    assert not (forbidden & set(output.keys()))
