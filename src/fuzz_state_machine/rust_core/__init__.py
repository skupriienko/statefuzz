"""Pure safe Rust core bridge with 1:1 pure-Python fallback."""

from fuzz_state_machine.rust_core.fallback import (
    check_invariants_py,
    fuzz_walks_py,
)
from fuzz_state_machine.rust_core.worker import (
    RustWorker,
    check_invariants,
    fuzz_walks,
    is_rust_available,
)

__all__ = [
    "RustWorker",
    "check_invariants",
    "check_invariants_py",
    "fuzz_walks",
    "fuzz_walks_py",
    "is_rust_available",
]
