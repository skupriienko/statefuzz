"""Edge cases and 100k-walk Rust/Python benchmark for fuzz_state_machine."""

from __future__ import annotations

import time

from fuzz_state_machine.rust_core import (
    fuzz_walks,
    fuzz_walks_py,
    is_rust_available,
)


def main() -> None:
    states = ["init", "review", "done"]
    terminals = ["done"]
    transitions = [("init", "review"), ("review", "init"), ("review", "done")]

    t0 = time.perf_counter()
    py_res = fuzz_walks_py(states, "init", terminals, transitions, trials=1000, seed=42)
    t_py = time.perf_counter() - t0

    trials = 100_000 if is_rust_available() else 1000
    t1 = time.perf_counter()
    rs_res = fuzz_walks(
        states, "init", terminals, transitions, trials=trials, seed=42, use_rust=is_rust_available()
    )
    t_rs = time.perf_counter() - t1

    print(
        f"Rust available: {is_rust_available()} | "
        f"py_walks={py_res['walks']} ({t_py*1000:.2f}ms) | "
        f"rs_walks={rs_res['walks']} ({t_rs*1000:.2f}ms)"
    )


if __name__ == "__main__":
    main()
