"""Quickstart example for fuzz_state_machine."""

from __future__ import annotations

from fuzz_state_machine import FSMSequenceEngine, PlanFuzzValidator


def main() -> None:
    engine = FSMSequenceEngine(seed=42)
    seq = engine.generate_sequence(intent="refactoring", is_mutation=True)
    print("Generated sequence:", seq["sequence"])

    spec = {
        "states": ["init", "plan", "done"],
        "start": "init",
        "terminals": ["done"],
        "transitions": [{"from": "init", "to": "plan"}, {"from": "plan", "to": "done"}],
    }
    val = PlanFuzzValidator(spec)
    ok, errs = val.validate_invariants()
    fuzz_ok, walks, msg = val.fuzz_paths(trials=100, seed=42)
    print(f"Invariants={ok} errors={errs} | fuzz_ok={fuzz_ok} walks={walks} ({msg})")


if __name__ == "__main__":
    main()
