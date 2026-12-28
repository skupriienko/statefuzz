# statefuzz

[![Version](https://img.shields.io/badge/version-1.1.1-blue.svg)](https://github.com/skupriienko/statefuzz/releases)
[![CI](https://github.com/skupriienko/statefuzz/actions/workflows/ci.yml/badge.svg)](https://github.com/skupriienko/statefuzz/actions)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](pyproject.toml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

**`statefuzz`** checks seven formal graph invariants—including backward-BFS co-reachability—and runs stochastic path fuzzing with an optional pure-safe Rust `SplitMix64` engine before any agent plan runs. It catches unreachable states, leaking terminals, and retry-loop cycle traps deterministically in milliseconds.

## The Problem

Agent plans fail silently when states are unreachable, terminals leak, or retry loops trap execution in cycles. Manual prompt reviews miss structural defects in multi-branch workflows, while full formal model checkers (TLA+, Spin) add heavy modeling overhead for everyday task plans.

```text
  plan.md / FSM spec (<= 32 states)
        |
        +--> PlanFuzzValidator (u32 bitmask forward + backward BFS)
        |      |-- 7 formal invariants & co-reachability
        |      +-- stochastic path fuzzing (Python or fsm-engine-rs SplitMix64)
        |
        +--> PASS (verified TaskState sequence) | FAIL (exact invariant errors)
```

## Quickstart

```python
from statefuzz import FSMSequenceEngine, PlanFuzzValidator

engine = FSMSequenceEngine(seed=42)
result = engine.generate_sequence(intent="refactoring", is_mutation=True)
print(result["sequence"])

validator = PlanFuzzValidator("examples/valid_plan.md")
is_valid, errors = validator.validate_invariants()
fuzz_ok, walks, msg = validator.fuzz_paths(trials=100, seed=42)
print(is_valid, fuzz_ok, walks)
```

CLI:

```bash
fsm-engine validate examples/valid_plan.md --trials 100
fsm-engine generate --intent refactoring --mutate
```

## Installation

```bash
pip install -e .
```

Optional Rust acceleration (`fsm-engine-rs` binary):

```bash
cargo build --release --manifest-path rust/Cargo.toml
```

## CLI & API Reference

| Interface | Signature / Command | Purpose |
| :--- | :--- | :--- |
| `PlanFuzzValidator(spec)` | `.validate_invariants() -> tuple[bool, list[str]]` | Check 7 formal FSM invariants + co-reachability |
| `PlanFuzzValidator.fuzz_paths` | `(trials=100, seed=None) -> tuple[bool, int, str]` | Stochastic walk fuzzer for cycle traps |
| `FSMSequenceEngine(seed)` | `.generate_sequence(intent, is_mutation) -> dict` | Generate verified `TaskState` execution sequence |
| `FSMOracle.validate_sequence` | `(sequence, is_mutation_task=False) -> tuple[bool, str]` | Verify transition edges and critique-before-mutation |
| `fsm-engine validate` | `<plan_path> [--trials N]` | CLI plan invariant & fuzz gate |
| `fsm-engine generate` | `[--intent NAME] [--mutate]` | CLI golden/fuzzed sequence generator |

## Benchmarks

State sets are encoded into `u32` bitmasks (`<= 32` states) for single-pass forward BFS reachability and backward BFS co-reachability checks. `rust/Cargo.toml` (`#![forbid(unsafe_code)]`) builds `fsm-engine-rs` (`--worker` stdio mode) with `SplitMix64` PRNG for deterministic cross-platform fuzzing, falling back transparently to pure Python when the binary is absent. Run `fsm-engine validate examples/valid_plan.md --trials 100` to measure local walk throughput.

## Competitive Comparison Matrix

| Capability | `statefuzz` | `LangGraph` | `TLA+` / `Spin` | `CrewAI` |
| :--- | :---: | :---: | :---: | :---: |
| 7 formal FSM invariants + co-reachability | Yes | No | Yes (manual spec) | No |
| Stochastic path fuzzing (`SplitMix64`) | Yes (Rust/Python) | No | Model check | No |
| Zero-dependency Python + optional safe Rust | Yes | No | JVM / C | No |
| Embeds directly in Markdown plan specs | Yes | No | No | No |

## When NOT to Use

- **Unbounded state spaces (>32 states):** Invariant 1 caps state machines at 32 states for bitmask verification; use a general model checker (TLA+, Spin) for larger protocol spaces.
- **Data-dependent branching guards:** Transitions are modeled as directed edges without predicate evaluation on payloads.
- **Full YAML 1.2 documents without `pyyaml`:** The zero-dependency fallback parser (`simple_yaml_parse`) handles standard inline `states: [...]` and `- { from: ..., to: ... }` blocks; install `.[yaml]` for arbitrary YAML formatting.

## Docs & Verification

- [Architecture](docs/ARCHITECTURE.md)
- [Competitive Research](docs/COMPETITIVE_RESEARCH.md)
- [Architecture & Rationale](docs/ARCHITECTURE_AND_RATIONALE.md)
- [Specifications](docs/spec.md)
- [Usage & Examples](docs/USAGE_AND_EXAMPLES.md)
- [Runnable Examples](examples/README.md)

Maintainer: Serhii Kupriienko (@skupriienko) — https://github.com/skupriienko · https://skupriienko.github.io/

## License

MIT © [Serhii Kupriienko](https://github.com/skupriienko)
