"""fuzz-state-machine: Invariant Fuzzing & Plan State Machine Engine for AI Agents."""

from fuzz_state_machine.fuzz import (
    VALID_TRANSITIONS,
    FSMOracle,
    FSMSequenceEngine,
    TaskState,
)
from fuzz_state_machine.oracle import PlanFuzzValidator

__version__ = "1.1.0"

__all__ = [
    "VALID_TRANSITIONS",
    "FSMOracle",
    "FSMSequenceEngine",
    "PlanFuzzValidator",
    "TaskState",
    "__version__",
]
