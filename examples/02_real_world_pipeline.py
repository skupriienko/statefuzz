"""Real-world plan markdown validation and cycle-trap detection example."""

from __future__ import annotations

from pathlib import Path

from fuzz_state_machine import PlanFuzzValidator


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    valid_plan = root / "examples" / "valid_plan.md"
    val = PlanFuzzValidator(valid_plan)
    ok, errs = val.validate_invariants()
    _fuzz_ok, walks, msg = val.fuzz_paths(trials=200, seed=7)
    print(f"valid_plan.md -> invariants={ok} errors={errs} walks={walks} msg={msg}")

    trap_spec = {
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
    trap_ok, trap_errs = PlanFuzzValidator(trap_spec).validate_invariants()
    print(f"trap_spec -> invariants={trap_ok} errors={trap_errs}")


if __name__ == "__main__":
    main()
