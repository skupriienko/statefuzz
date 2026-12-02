"""Unit tests for fuzz_state_machine bug fixes and core invariants."""

from __future__ import annotations

import builtins
import random
from typing import Any

from fuzz_state_machine import (
    FSMOracle,
    FSMSequenceEngine,
    PlanFuzzValidator,
    TaskState,
    __version__,
)
from fuzz_state_machine.oracle import simple_yaml_parse


def test_version_and_state_dedup() -> None:
    assert __version__ == "1.1.0"
    val = PlanFuzzValidator(
        {
            "states": ["a", "a", "b"],
            "start": "a",
            "terminals": ["b", "b"],
            "transitions": [{"from": "a", "to": "b"}],
        }
    )
    assert val.states == ["a", "b"]
    assert val.terminals == ["b"]
    ok, errs = val.validate_invariants()
    assert ok, errs


def test_simple_yaml_parse_survives_missing_pyyaml(monkeypatch: Any) -> None:
    real_import = builtins.__import__

    def fake_import(name: str, *args: Any, **kwargs: Any) -> Any:
        if name == "yaml":
            raise ModuleNotFoundError("No module named 'yaml'")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", fake_import)
    parsed = simple_yaml_parse(
        "states: [init, done]\nstart: init\nterminals: [done]\n- { from: init, to: done }\n"
    )
    assert parsed["states"] == ["init", "done"]
    assert parsed["start"] == "init"
    assert parsed["transitions"] == [{"from": "init", "to": "done"}]


def test_isolated_prng_does_not_mutate_global_random() -> None:
    random.seed(999)
    expected = random.random()
    random.seed(999)
    _ = FSMSequenceEngine(seed=123).generate_sequence(intent="investigation")
    assert random.random() == expected


def test_oracle_rejects_illegal_transition_and_backward_bfs_catches_trap() -> None:
    ok, msg = FSMOracle.validate_sequence([TaskState.IDLE, TaskState.SYNTHESIS])
    assert not ok
    assert "Illegal transition" in msg

    val = PlanFuzzValidator(
        {
            "states": ["start", "trap_a", "trap_b", "done"],
            "start": "start",
            "terminals": ["done"],
            "transitions": [
                {"from": "start", "to": "done"},
                {"from": "start", "to": "trap_a"},
                {"from": "trap_a", "to": "trap_b"},
                {"from": "trap_b", "to": "trap_a"},
            ],
        }
    )
    inv_ok, errs = val.validate_invariants()
    assert not inv_ok
    assert any("cycle trap" in e for e in errs)
