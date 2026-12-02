"""Integration tests for fsm-engine CLI and Rust worker."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from fuzz_state_machine.rust_core import (
    check_invariants,
    fuzz_walks,
    is_rust_available,
)


def test_cli_validate_and_generate() -> None:
    root = Path(__file__).resolve().parents[2]
    proc = subprocess.run(
        [
            sys.executable,
            "-m",
            "fuzz_state_machine.cli",
            "validate",
            str(root / "examples" / "valid_plan.md"),
            "--trials",
            "25",
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    assert "PLAN_FUZZ:25/25 EXIT:0" in proc.stdout

    gen = subprocess.run(
        [
            sys.executable,
            "-m",
            "fuzz_state_machine.cli",
            "generate",
            "--intent",
            "refactoring",
            "--mutate",
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    data = json.loads(gen.stdout)
    assert data["verified"] is True


def test_rust_worker_integration() -> None:
    states = ["init", "step", "done"]
    terminals = ["done"]
    transitions = [("init", "step"), ("step", "done")]
    chk = check_invariants(states, "init", terminals, transitions, use_rust=is_rust_available())
    assert chk["ok"] is True
    assert chk["valid"] is True
    fz = fuzz_walks(
        states, "init", terminals, transitions, trials=50, seed=42, use_rust=is_rust_available()
    )
    assert fz["ok"] is True
    assert fz["fuzz_ok"] is True
    assert fz["walks"] == 50
