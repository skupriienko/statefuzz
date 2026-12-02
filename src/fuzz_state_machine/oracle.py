#!/usr/bin/env python3
"""oracle.py — Plan State-Machine Invariant & Fuzzing Sensor."""

from __future__ import annotations

import random
import re
from collections import deque
from pathlib import Path
from typing import Any


def extract_yaml_from_markdown(content: str) -> str:
    """Extract YAML code blocks that define states/transitions."""
    yaml_blocks = re.findall(r"```(?:yaml|yml)?\s*\n(.*?)\n```", content, re.DOTALL)
    for block in yaml_blocks:
        if "states:" in block and ("transitions:" in block or "start:" in block):
            return str(block)
    return content


def simple_yaml_parse(text: str) -> dict[str, Any]:
    """Lightweight pure-python parser for state machine yaml structures."""
    try:
        import yaml

        try:
            res = yaml.safe_load(text)
            if isinstance(res, dict):
                return res
        except yaml.YAMLError:
            pass
    except (ImportError, ValueError, TypeError, OSError):
        pass

    data: dict[str, Any] = {"states": [], "start": None, "terminals": [], "transitions": []}
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue

        if stripped.startswith("states:"):
            val = stripped[len("states:") :].strip()
            if val.startswith("[") and val.endswith("]"):
                items = [x.strip() for x in val[1:-1].split(",") if x.strip()]
                data["states"].extend(items)
        elif stripped.startswith("start:"):
            data["start"] = stripped[len("start:") :].strip()
        elif stripped.startswith("terminals:"):
            val = stripped[len("terminals:") :].strip()
            if val.startswith("[") and val.endswith("]"):
                items = [x.strip() for x in val[1:-1].split(",") if x.strip()]
                data["terminals"].extend(items)
        elif "- { from:" in stripped or "- {from:" in stripped:
            m = re.search(r"from:\s*([A-Za-z0-9_-]+).*?to:\s*([A-Za-z0-9_-]+)", stripped)
            if m:
                data["transitions"].append({"from": m.group(1), "to": m.group(2)})

    return data


class PlanFuzzValidator:
    """Rigorous state machine invariant checker and stochastic path fuzzer."""

    MAX_SPEC_FILE_BYTES = 5 * 1024 * 1024

    def __init__(self, spec: dict[str, Any] | str | Path) -> None:
        if isinstance(spec, (str, Path)) and self._is_existing_path(spec):
            p = Path(spec)
            if p.stat().st_size > self.MAX_SPEC_FILE_BYTES:
                raise ValueError(
                    f"Specification file exceeds maximum allowable size ({self.MAX_SPEC_FILE_BYTES} bytes)"
                )
            content = p.read_text(encoding="utf-8", errors="replace")
            yaml_text = extract_yaml_from_markdown(content)
            self.data = simple_yaml_parse(yaml_text)
        elif isinstance(spec, str):
            if len(spec.encode("utf-8")) > self.MAX_SPEC_FILE_BYTES:
                raise ValueError(
                    f"Specification string exceeds maximum allowable size ({self.MAX_SPEC_FILE_BYTES} bytes)"
                )
            yaml_text = extract_yaml_from_markdown(spec)
            self.data = simple_yaml_parse(yaml_text)
        elif isinstance(spec, dict):
            self.data = spec
        else:
            raise ValueError(f"Invalid state machine specification: {spec}")

        raw_states = self.data.get("states") or []
        raw_terminals = self.data.get("terminals") or []
        self.states: list[str] = list(dict.fromkeys(str(s) for s in raw_states))
        start_val = self.data.get("start")
        self.start: str | None = str(start_val) if start_val else None
        self.terminals: list[str] = list(dict.fromkeys(str(t) for t in raw_terminals))
        self.transitions: list[dict[str, Any]] = list(self.data.get("transitions") or [])

    @staticmethod
    def _is_existing_path(spec: str | Path) -> bool:
        try:
            return Path(spec).is_file()
        except OSError:
            return False

    def validate_invariants(self) -> tuple[bool, list[str]]:
        """Validate all 7 formal state machine invariants including co-reachability."""
        errors: list[str] = []

        if not (2 <= len(self.states) <= 32):
            errors.append(f"Invariant 1 violated: state count {len(self.states)} not in [2..32]")

        if not self.start:
            errors.append("Invariant 2 violated: start state is missing")
        elif self.start not in self.states:
            errors.append(
                f"Invariant 2 violated: start state '{self.start}' not in declared states"
            )

        if not self.terminals:
            errors.append("Invariant 3 violated: terminals list is empty")
        for t in self.terminals:
            if t not in self.states:
                errors.append(f"Invariant 3 violated: terminal state '{t}' not in declared states")

        adj: dict[str, list[str]] = {s: [] for s in self.states}
        rev_adj: dict[str, list[str]] = {s: [] for s in self.states}
        for tr in self.transitions:
            frm = tr.get("from")
            to = tr.get("to")
            if frm not in self.states:
                errors.append(f"Invariant 4 violated: transition from unknown state '{frm}'")
            if to not in self.states:
                errors.append(f"Invariant 4 violated: transition to unknown state '{to}'")
            if isinstance(frm, str) and isinstance(to, str) and frm in adj and to in rev_adj:
                adj[frm].append(to)
                rev_adj[to].append(frm)

        for s in self.states:
            if s not in self.terminals and not adj.get(s):
                errors.append(
                    f"Invariant 5 violated: non-terminal state '{s}' has no outgoing transitions (deadlock)"
                )

        for t in self.terminals:
            if adj.get(t):
                errors.append(
                    f"Invariant 6 violated: terminal state '{t}' has outgoing transitions (not terminal)"
                )

        reachable: set[str] = set()
        if self.start and self.start in self.states:
            queue: deque[str] = deque([self.start])
            reachable.add(self.start)
            while queue:
                curr = queue.popleft()
                for nxt in adj.get(curr, []):
                    if nxt not in reachable:
                        reachable.add(nxt)
                        queue.append(nxt)

        for s in self.states:
            if s not in reachable:
                errors.append(
                    f"Invariant 7 violated: state '{s}' is unreachable from start '{self.start}'"
                )

        # Backward BFS co-reachability check for cycle traps
        coreachable: set[str] = {t for t in self.terminals if t in self.states}
        back_q: deque[str] = deque(coreachable)
        while back_q:
            curr = back_q.popleft()
            for prev in rev_adj.get(curr, []):
                if prev not in coreachable:
                    coreachable.add(prev)
                    back_q.append(prev)

        for s in self.states:
            if s in reachable and s not in coreachable:
                errors.append(
                    f"Invariant 7 violated: state '{s}' cannot reach any terminal (cycle trap)"
                )

        return len(errors) == 0, errors

    def fuzz_paths(self, trials: int = 100, seed: int | None = None) -> tuple[bool, int, str]:
        """Fuzz random path walks using an isolated PRNG to detect cycles and verify terminal reachability."""
        adj: dict[str, list[str]] = {s: [] for s in self.states}
        for tr in self.transitions:
            frm, to = tr.get("from"), tr.get("to")
            if isinstance(frm, str) and isinstance(to, str) and frm in adj and to in self.states:
                adj[frm].append(to)

        rng = random.Random(seed)  # nosec B311
        completed_walks = 0
        max_steps = max(len(self.states) * 10, 100)

        for _ in range(trials):
            if not self.start:
                return False, completed_walks, "Start state is missing"
            curr: str = self.start
            visited = [curr]
            steps = 0
            while curr not in self.terminals and steps < max_steps:
                neighbors = adj.get(curr, [])
                if not neighbors:
                    break
                curr = rng.choice(neighbors)
                visited.append(curr)
                steps += 1

            if curr in self.terminals:
                completed_walks += 1
            else:
                return (
                    False,
                    completed_walks,
                    f"Fuzz path exceeded step limit ({max_steps}) without reaching terminal: {' -> '.join(visited[:15])}...",
                )

        return (
            True,
            completed_walks,
            f"Successfully fuzzed {completed_walks}/{trials} random walks to terminal.",
        )
