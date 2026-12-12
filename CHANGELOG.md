# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html)
with secondary CalVer release tracking (`YYYY.MM.DD.N`).

## [1.1.2] - 2026-12-12

### Changed
- Standardized CI matrix, packaging floors, 5-tier smoke tests, and release hygiene.

## [1.1.1] - 2026-12-08

### Changed
- Renamed package and repository from `fuzz-state-machine` (`fuzz_state_machine`) to `statefuzz` (`statefuzz`).
- Added `docs/spec.md`, updated `README.md` with technical architecture reference and maintainer metadata, and refreshed package description.

## [1.1.0] - 2026-11-03 (CalVer: 2026.11.03.1)

### Changed
- Refactored FSME state engine with clean OOP validators and deterministic seedable fuzzing.
- Enhanced cycle trap, island state, and invariant safety oracle detection.
- All 8 comprehensive stress benchmarks passing in <0.7s.

## [1.0.0] - 2026-11-02 (CalVer: 2026.11.02.1)

### Added
- Initial public open-source release of `statefuzz` (Deterministic Invariant Fuzzer & Planning State Machine Engine).
- Formal 7-invariant state machine verification for agent multi-step plans.
- Stochastic 100-walk path fuzzing detecting deadlock and cycle risks in <10ms.
- Standard PEP 517/621 packaging with zero external runtime dependencies.
- Dedicated Kilo Code agent rule and CLI runner.
- Full PEP 517/621 packaging (`pyproject.toml`, `setup.py`, `MANIFEST.in`, `src/*/py.typed`).
- Native Kilo Code / Kilo integration (`.kilo/kilo.jsonc`, `.kilo/rules/`, `.kilocoderules`).
- Developer tooling: Ruff linter, Mypy strict typing, pre-commit hooks, GitHub Actions CI matrix (Python 3.10–3.13).
- Comprehensive stress benchmarks under extreme concurrency (`tests/test_stress.py`).
- One-line deployment script (`install.sh`).
- Permissive MIT License.
