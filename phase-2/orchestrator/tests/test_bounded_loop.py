"""Bounded Tool Loop state machine tests."""
import importlib.util
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
SRC = BASE / "src"


def load_module(module_name: str):
    path = SRC / f"{module_name}.py"
    spec = importlib.util.spec_from_file_location(module_name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_quick_loop_initial_state_and_max_rounds():
    module = load_module("bounded_loop")
    loop = module.BoundedLoop(mode="quick")
    assert loop.round == 0
    assert loop.tool_runs == 0
    assert loop.should_stop() is False
    assert loop.stop_reason is None

    loop.record_round_result(new_signal_count=1)
    assert loop.round == 1
    assert loop.should_stop() is True
    assert loop.stop_reason == "max_rounds"


def test_stops_after_two_empty_rounds():
    module = load_module("bounded_loop")
    loop = module.BoundedLoop(mode="deep")
    loop.record_round_result(new_signal_count=0)
    assert loop.should_stop() is False
    loop.record_round_result(new_signal_count=0)
    assert loop.should_stop() is True
    assert loop.stop_reason == "no_new_signals"


def test_non_empty_round_resets_empty_counter():
    module = load_module("bounded_loop")
    loop = module.BoundedLoop(mode="deep")
    loop.record_round_result(new_signal_count=0)
    loop.record_round_result(new_signal_count=2)
    loop.record_round_result(new_signal_count=0)
    assert loop.should_stop() is False
    assert loop.stop_reason is None


def test_user_stop_sets_stop_reason():
    module = load_module("bounded_loop")
    loop = module.BoundedLoop(mode="standard")
    loop.record_round_result(new_signal_count=1)
    loop.request_stop()
    assert loop.should_stop() is True
    assert loop.stop_reason == "user_stop"
