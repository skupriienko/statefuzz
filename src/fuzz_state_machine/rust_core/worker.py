"""Persistent length-prefixed UTF-8 pipe worker for fsm-engine-rs."""

from __future__ import annotations

import atexit
import json
import os
import shutil
import subprocess  # nosec B404
import threading
from pathlib import Path
from typing import Any

from fuzz_state_machine.rust_core.fallback import check_invariants_py, fuzz_walks_py


def _find_binary() -> Path | None:
    env_bin = os.environ.get("FSM_ENGINE_RS_BIN")
    if env_bin:
        p = Path(env_bin)
        if p.is_file():
            return p

    repo_root = Path(__file__).resolve().parents[3]
    for profile in ("release", "debug"):
        candidate = repo_root / "rust" / "target" / profile / "fsm-engine-rs"
        if candidate.is_file():
            return candidate
        exe_candidate = candidate.with_suffix(".exe")
        if exe_candidate.is_file():
            return exe_candidate

    which_path = shutil.which("fsm-engine-rs")
    return Path(which_path) if which_path else None


class RustWorker:
    """Thread-safe persistent subprocess worker communicating over length-prefixed UTF-8 pipes."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._proc: subprocess.Popen[bytes] | None = None
        self._bin_path: Path | None = _find_binary()
        atexit.register(self.close)

    @property
    def available(self) -> bool:
        return self._bin_path is not None and self._bin_path.is_file()

    def _ensure_started(self) -> bool:
        if not self.available or self._bin_path is None:
            return False
        if self._proc is not None and self._proc.poll() is None:
            return True
        try:
            self._proc = subprocess.Popen(  # nosec B603
                [str(self._bin_path), "--worker"],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                shell=False,
            )
            return True
        except OSError:
            self._proc = None
            return False

    def request(self, payload: str) -> dict[str, Any] | None:
        """Send a length-prefixed UTF-8 request and parse JSON response."""
        with self._lock:
            if not self._ensure_started() or self._proc is None:
                return None
            if self._proc.stdin is None or self._proc.stdout is None:
                return None
            try:
                encoded = payload.encode("utf-8")
                header = f"{len(encoded)}\n".encode("ascii")
                self._proc.stdin.write(header + encoded)
                self._proc.stdin.flush()

                resp_header = self._proc.stdout.readline()
                if not resp_header:
                    self.close()
                    return None
                resp_len = int(resp_header.decode("ascii").strip())
                resp_bytes = self._proc.stdout.read(resp_len)
                if len(resp_bytes) != resp_len:
                    self.close()
                    return None
                parsed = json.loads(resp_bytes.decode("utf-8"))
                return parsed if isinstance(parsed, dict) else None
            except (OSError, ValueError, json.JSONDecodeError):
                self.close()
                return None

    def close(self) -> None:
        if self._proc is not None:
            try:
                if self._proc.stdin:
                    self._proc.stdin.close()
                self._proc.terminate()
                self._proc.wait(timeout=2)
            except (OSError, subprocess.SubprocessError):
                try:
                    self._proc.kill()
                except OSError:
                    pass
            finally:
                self._proc = None


_DEFAULT_WORKER = RustWorker()


def is_rust_available() -> bool:
    """Return True if the compiled fsm-engine-rs binary is available."""
    return _DEFAULT_WORKER.available


def check_invariants(
    states: list[str],
    start: str | None,
    terminals: list[str],
    transitions: list[tuple[str, str]],
    *,
    use_rust: bool = True,
) -> dict[str, Any]:
    """Validate 7 FSM invariants using Rust worker if available, else Python fallback."""
    if use_rust and _DEFAULT_WORKER.available:
        lines = [
            "CHECK",
            ",".join(states),
            start or "",
            ",".join(terminals),
            *[f"{f}\t{t}" for f, t in transitions],
        ]
        resp = _DEFAULT_WORKER.request("\n".join(lines))
        if resp and resp.get("ok"):
            return resp
    return check_invariants_py(states, start, terminals, transitions)


def fuzz_walks(
    states: list[str],
    start: str | None,
    terminals: list[str],
    transitions: list[tuple[str, str]],
    trials: int = 100,
    seed: int = 42,
    *,
    use_rust: bool = True,
) -> dict[str, Any]:
    """Run SplitMix64 random-walk fuzzer using Rust worker if available, else Python fallback."""
    if use_rust and _DEFAULT_WORKER.available:
        lines = [
            "FUZZ",
            ",".join(states),
            start or "",
            ",".join(terminals),
            f"{trials}\t{seed}",
            *[f"{f}\t{t}" for f, t in transitions],
        ]
        resp = _DEFAULT_WORKER.request("\n".join(lines))
        if resp and resp.get("ok"):
            return resp
    return fuzz_walks_py(states, start, terminals, transitions, trials=trials, seed=seed)
