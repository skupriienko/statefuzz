# statefuzz Technical Specification

## 1. Scope & Guarantees
`statefuzz` (`fsm-engine` CLI, optional `fsm-engine-rs` Rust worker) verifies finite-state agent execution plans against 7 formal graph invariants and runs deterministic stochastic path fuzzing.

## 2. Formal Invariants & Interfaces
- **7 Invariants (`PlanFuzzValidator.validate_invariants()`):**
  1. State count bounded to `<= 32` states (bitmask verification).
  2. Valid initial state present.
  3. At least one terminal state present.
  4. All states reachable from initial state (forward BFS).
  5. All states co-reachable to at least one terminal state (backward BFS).
  6. No dead-end non-terminal states.
  7. Every transition references declared states.
- **Stochastic Path Fuzzer (`PlanFuzzValidator.fuzz_paths(trials, seed)`):** Executes `SplitMix64`-seeded random walks to detect cycle traps and unbounded loops.
- **Sequence Oracle (`FSMSequenceEngine`, `FSMOracle`):** Generates and validates `TaskState` sequences, enforcing critique-before-mutation on mutation tasks.
- **CLI (`fsm-engine`):** `fsm-engine validate <plan_path> [--trials N]`, `fsm-engine generate [--intent NAME] [--mutate]`.

## 3. Non-Goals
- Does not verify unbounded state spaces (`> 32` states) or data-dependent branch predicates.
