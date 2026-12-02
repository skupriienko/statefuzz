"""Mutation-readiness tests for fuzz_state_machine."""

from __future__ import annotations

from pathlib import Path

import tomllib


def test_mutmut_configuration_present() -> None:
    root = Path(__file__).resolve().parents[2]
    data = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
    mut = data["tool"]["mutmut"]
    assert mut["paths_to_mutate"] == ["src/fuzz_state_machine/"]
    assert mut["tests_dir"] == ["tests/"]
