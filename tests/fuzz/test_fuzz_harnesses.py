"""Fuzzing harnesses for fuzz_state_machine (atheris-compatible + >=300 adversarial inputs)."""

from __future__ import annotations

import random

from fuzz_state_machine.oracle import PlanFuzzValidator, simple_yaml_parse

try:
    import atheris  # type: ignore[import-not-found]
except ImportError:  # pragma: no cover
    atheris = None


def fuzz_one_input(data: bytes) -> None:
    if atheris is not None:
        fdp = atheris.FuzzedDataProvider(data)
        text = fdp.ConsumeUnicodeNoSurrogates(256)
    else:
        text = data.decode("utf-8", errors="ignore")

    parsed = simple_yaml_parse(text)
    assert isinstance(parsed, dict)
    val = PlanFuzzValidator(text)
    ok, errs = val.validate_invariants()
    assert isinstance(ok, bool)
    assert isinstance(errs, list)


def test_adversarial_fuzz_corpus_320_inputs() -> None:
    rng = random.Random(42)
    for _ in range(320):
        length = rng.randint(0, 128)
        payload = bytes(rng.randint(0, 255) for _ in range(length))
        fuzz_one_input(payload)
    for edge in [b"", b"states: [a, b]\nstart: a\nterminals: [b]\n", b":::{{{["]:
        fuzz_one_input(edge)
