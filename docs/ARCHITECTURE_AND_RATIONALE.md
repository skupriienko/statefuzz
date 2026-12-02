# Architecture & Rationale

## 1. Seven Formal Invariants & Backward-BFS Co-Reachability

`PlanFuzzValidator.validate_invariants()` enforces:
1. Bounded state count ($2 \le |S| \le 32$, deduplicated while preserving order).
2. Single declared `start` state in $S$.
3. At least one declared terminal state in $S$.
4. Every transition connects declared states (no ghost states).
5. Every non-terminal state has $\ge 1$ outgoing edge (no dead ends).
6. Terminal states have $0$ outgoing edges (absorbing terminals).
7. Forward BFS reachability from `start` AND backward BFS co-reachability from `terminals` (catches cycle traps where a reachable strongly connected component has no path to any terminal).

## 2. Isolated PRNG & Transition Verification

`FSMSequenceEngine` and `PlanFuzzValidator.fuzz_paths` use isolated `random.Random(seed)` instances so they never mutate Python's global `random` state. `FSMOracle.validate_sequence` checks both safety ordering (`CRITIQUE_GATE` before `MUTATION_PREPARE`) and legal edge membership against `VALID_TRANSITIONS`.

## 3. Pure Safe Rust Core (`fsm-engine-rs`)

`rust/src/lib.rs` enforces `#![forbid(unsafe_code)]` with zero external crates. It encodes state sets in `u32` bitmasks for $O(1)$ membership checks during forward/backward BFS and uses a `SplitMix64` PRNG for 100k-walk fuzzing over a persistent `--worker` pipe.
