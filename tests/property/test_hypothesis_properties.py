"""Property-based tests and Rust<->Python parity for fuzz_state_machine."""

from __future__ import annotations

from hypothesis import given, settings
from hypothesis import strategies as st
from hypothesis.stateful import RuleBasedStateMachine, rule

from fuzz_state_machine import FSMOracle, TaskState
from fuzz_state_machine.rust_core import (
    check_invariants,
    check_invariants_py,
    is_rust_available,
)


@given(n_mid=st.integers(min_value=1, max_value=8))
@settings(max_examples=25, deadline=None)
def test_rust_python_parity_linear_chain(n_mid: int) -> None:
    states = ["s0"] + [f"m{i}" for i in range(n_mid)] + ["done"]
    transitions = [(states[i], states[i + 1]) for i in range(len(states) - 1)]
    py_res = check_invariants_py(states, "s0", ["done"], transitions)
    rs_res = check_invariants(states, "s0", ["done"], transitions, use_rust=is_rust_available())
    assert py_res["valid"] == rs_res["valid"] is True


class OracleStateMachine(RuleBasedStateMachine):
    """Stateful model verifying valid transitions from REASONING reach SYNTHESIS."""

    def __init__(self) -> None:
        super().__init__()
        self.seq = [TaskState.REASONING]

    @rule()
    def step_to_synthesis(self) -> None:
        candidate = [*self.seq, TaskState.SANDBOX_COMPUTE, TaskState.SYNTHESIS]
        ok, msg = FSMOracle.validate_sequence(candidate, is_mutation_task=False)
        assert ok, msg


TestOracleStateful = OracleStateMachine.TestCase
