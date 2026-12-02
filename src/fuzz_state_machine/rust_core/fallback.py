"""1:1 pure-Python fallback for fuzz_state_machine.rust_core."""

from __future__ import annotations

from typing import Any

from fuzz_state_machine.oracle import PlanFuzzValidator


def check_invariants_py(
    states: list[str],
    start: str | None,
    terminals: list[str],
    transitions: list[tuple[str, str]],
) -> dict[str, Any]:
    """Pure-Python 7-invariant checker matching fsm-engine-rs."""
    spec = {
        "states": list(states),
        "start": start,
        "terminals": list(terminals),
        "transitions": [{"from": f, "to": t} for f, t in transitions],
    }
    valid, errors = PlanFuzzValidator(spec).validate_invariants()
    return {"ok": True, "valid": valid, "errors": errors}


def fuzz_walks_py(
    states: list[str],
    start: str | None,
    terminals: list[str],
    transitions: list[tuple[str, str]],
    trials: int = 100,
    seed: int | None = 42,
) -> dict[str, Any]:
    """Pure-Python random walk fuzzer matching fsm-engine-rs."""
    spec = {
        "states": list(states),
        "start": start,
        "terminals": list(terminals),
        "transitions": [{"from": f, "to": t} for f, t in transitions],
    }
    fuzz_ok, walks, message = PlanFuzzValidator(spec).fuzz_paths(trials=trials, seed=seed)
    return {"ok": True, "fuzz_ok": fuzz_ok, "walks": walks, "message": message}
