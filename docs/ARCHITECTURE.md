# `statefuzz` Architecture (`v1.1.1`)

`statefuzz` verifies finite state machine (FSM) task plans before any AI coding agent executes them. It enforces seven formal graph invariants—including backward-BFS co-reachability—and runs seeded stochastic path fuzzing using a compact `u32` bitmask engine in Python (`FSMSequenceEngine`, `PlanFuzzValidator`) with optional pure-safe Rust acceleration (`fsm-engine-rs`, `SplitMix64` PRNG).

## 1. Dual-Plane Verification Pipeline

```text
  plan.md / FSM specification (<= 32 states, TaskState nodes)
        |
        v  1. Parse & Bitmask Encoding
  u32 Adjacency Bitmasks (forward + reverse transition graphs)
        |
        +--> 2a. PlanFuzzValidator.validate_invariants()
        |        |-- 7 formal graph invariants (determinism, bounds, start/terminal)
        |        +-- Forward BFS reachability + Backward BFS co-reachability
        |
        +--> 2b. PlanFuzzValidator.fuzz_paths(trials=N, seed=S)
        |        |-- Pure-Python stdlib fallback OR
        |        +-- fsm-engine-rs (SplitMix64 deterministic walk fuzzer)
        |
        v  3. Decision Gate
  PASS (verified TaskState sequence)  |  FAIL (exact invariant violation list)
```

## 2. Core Components & Real API Surface

| Component | Symbol / Binary | Responsibility | Invariant |
| :--- | :--- | :--- | :--- |
| **Sequence Generator** | `statefuzz.FSMSequenceEngine` | Generates intent-scoped `TaskState` sequences (`generate_sequence(intent, is_mutation)`) | Deterministic under explicit `seed` |
| **Invariant Validator** | `statefuzz.PlanFuzzValidator` | Parses `plan.md` FSMs and checks 7 formal graph invariants (`validate_invariants()`) | Zero unreachable or dead-end states |
| **Path Fuzzer** | `PlanFuzzValidator.fuzz_paths()` | Executes bounded stochastic random walks (`trials`, `seed`) | Catches retry-loop cycle traps |
| **CLI Runner** | `fsm-engine` (`validate`, `generate`) | Sub-second CI/CD pre-flight verification gate | Exit non-zero on invariant failure |
| **Rust Worker** | `fsm-engine-rs` (`rust/Cargo.toml`) | Pure-safe Rust `SplitMix64` path-fuzzing accelerator | Bit-identical parity with Python |

## 3. Formal Graph Invariants (7-Invariant Gate)

1. **Bounded State Space (`<= 32` states):** Every FSM maps cleanly into a single `u32` bitmask for constant-time set membership, union, and intersection without heap allocation inside hot loops.
2. **Valid Start State:** Exactly one designated initial state exists inside the parsed plan graph.
3. **Valid Terminal State(s):** At least one accepting terminal state exists and is explicitly declared.
4. **Forward Reachability:** Forward BFS from the start state must visit every declared state; unreachable orphan states fail immediately.
5. **Backward Co-Reachability:** Backward BFS from terminal states must reach every declared state; deadlock traps with no exit path to a terminal fail immediately.
6. **Terminal Non-Leakage:** Terminal states may not have outgoing transitions that silently restart or leak execution back into active work states.
7. **Bounded Cycle / Retry-Loop Safety:** Stochastic walks verify that retry loops terminate within configured step budgets rather than trapping agents indefinitely.

## 4. Dual-Kernel Determinism & Rust Parity

`statefuzz` uses the `SplitMix64` PRNG in both its pure-Python fallback and optional `fsm-engine-rs` binary. Given the same `(plan.md, trials, seed)`, both backends explore identical transition sequences and report matching pass/fail verdicts. When `fsm-engine-rs` is not compiled, Python runs seamlessly with zero third-party runtime dependencies.

## 5. AIAG-VDA FMEA Controls

| Failure Mode | Potential Effect | Severity | Detection / Control | Mitigation |
| :--- | :--- | :-: | :--- | :--- |
| Unreachable state in `plan.md` | Dead workflow branch never tested | Medium | Forward BFS over `u32` bitmask | Reject plan in `validate_invariants()` |
| Deadlock / non-co-reachable state | Agent hangs permanently | Critical | Backward BFS from terminal set | Emit exact trapped state IDs |
| Outgoing edge from terminal state | Infinite restart / double execution | High | Terminal non-leakage check | Fail closed prior to execution |
| Unbounded retry cycle | Token/cost exhaustion in LLM loop | High | Seeded `SplitMix64` stochastic walks | Flag cycle-trap step-budget overflow |
| State count exceeds `u32` width (`>32`) | Bit-shift overflow | High | Explicit state-cardinality bound check | Fail loudly before bitmask construction |
| Non-deterministic CI fuzz failure | Unreproducible flake | Medium | Explicit `--seed` parameter + `SplitMix64` | Replay exact failing seed locally |
| Missing Rust binary in bare env | Broken CLI execution | Low | Automatic fallback to Python backend | Zero-dependency stdlib execution |
| Ambiguous transition target in Markdown | Silently dropped edge | Medium | Strict parser validation | Surface explicit line/state error |

## 6. Operational & Performance Characteristics

- **Memory footprint:** `O(1)` bitmask state vectors (`u32`) for plans up to 32 states; zero external database or daemon required.
- **Latency:** Millisecond-scale verification for `100–500` stochastic trials inside CI/CD pipelines or pre-execution hooks.
- **Zero-egress execution:** All parsing, invariant checking, and fuzzing operate strictly on local files.
- **CI integration:** Invoke `fsm-engine validate examples/valid_plan.md --trials 100` as a deterministic pre-flight gate.

## 7. Packaging & Verification Layout

- `pyproject.toml`: Python `>= 3.10` package configuration and `fsm-engine` console script entrypoint.
- `rust/Cargo.toml`: Optional `#![forbid(unsafe_code)]` Rust acceleration crate building `fsm-engine-rs`.
- `examples/valid_plan.md`: Reference FSM plan demonstrating valid 7-invariant structure.
- `tests/`: Automated unit and integration verification suite.

## 8. Design Trade-Offs

- **Why `u32` bitmasks instead of general graph objects?** Up to 32 states covers virtually all single-task AI agent plans while keeping BFS operations allocation-free and trivial to verify in both Python and Rust.
- **Why backward BFS + stochastic fuzzing?** Static invariants catch structural disconnects, while `SplitMix64` random walks expose probabilistic retry-loop traps across multi-branch transitions.
- **Why optional Rust?** Most single-plan checks finish in milliseconds in pure Python; `fsm-engine-rs` accelerates high-trial CI sweeps without imposing a compiler requirement on casual users.

## 9. Related Documentation

- [README.md](../README.md) — Quickstart, CLI, and Python API overview.
- [COMPETITIVE_RESEARCH.md](COMPETITIVE_RESEARCH.md) — Comparison vs Hypothesis, Atheris, AFLNet, StateAFL, BooFuzz, and TLA+.

## 10. Extension Boundaries

- Do **not** expand `statefuzz` into a distributed temporal logic checker; route concurrent multi-process safety proofs directly to `TLA+` / `Apalache`.
- Do **not** couple `PlanFuzzValidator` to live LLM API calls; keep plan verification strictly offline, fast, and deterministic.
- Preserve bit-identical `SplitMix64` transition semantics across both Python and `fsm-engine-rs` whenever modifying walk algorithms.
- Keep all CLI exit codes deterministic so automated CI/CD gates and agent hooks can distinguish pass from invariant failure unambiguously.
- Document any new graph invariant alongside a minimal failing fixture under `tests/` and an updated row in the FMEA table above.

## 11. Sample `plan.md` Invariant Checklist

- Single entry state declared unambiguously.
- At least one terminal accepting state declared unambiguously.
- Zero orphan states unreachable via forward BFS from entry.
- Zero deadlock states unreachable via backward BFS from terminals.
- Zero outgoing transitions from any terminal state.
- Retry transitions explicitly bounded by maximum walk step count.
- State cardinality `<= 32` so adjacency fits inside one `u32` bitmask.
- Deterministic PRNG seed passed explicitly for CI reproducibility.
- `fsm-engine validate` returns exit code `0` on valid plans.
- `fsm-engine validate` returns non-zero with exact invariant IDs on invalid plans.
- Both Python fallback and `fsm-engine-rs` agree identically on pass/fail verdicts.
- Zero network calls executed during validation or fuzzing.
- Zero writes performed outside stdout/stderr during `validate`.
- `examples/valid_plan.md` passes under `--trials 100`.
- `FSMSequenceEngine(seed=42)` reproduces identical sequences across runs.
- Mutation flags (`is_mutation=True`) remain cleanly scoped to allowed transitions.
- Documentation stays aligned with live CLI subcommands (`validate`, `generate`).
- `cargo test` passes inside `rust/` when building optional acceleration.
