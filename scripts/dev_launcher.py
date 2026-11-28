"""Multi-Service Development Launcher for django-lightning.

Launches and supervises the django-bolt API server and SAQ background worker concurrently
in local development with graceful shutdown handling.

Usage:
    python scripts/dev_launcher.py
    uv run python scripts/dev_launcher.py
"""

from __future__ import annotations

import os
import signal
import subprocess  # nosec B404 - dev tooling launches local processes
import sys
import time
from collections.abc import Sequence
from pathlib import Path

ServiceSpec = tuple[str, list[str]]


def terminate_processes(
    processes: Sequence[tuple[str, subprocess.Popen[bytes] | subprocess.Popen[str]]],
    timeout: float = 5.0,
) -> None:
    """Gracefully terminate all running child processes, then kill after timeout."""
    for name, proc in processes:
        if proc.poll() is not None:
            continue
        print(f"  Terminating {name} process (PID {proc.pid})...")
        try:
            proc.terminate()
        except OSError as exc:
            print(f"  Could not terminate {name} process (PID {proc.pid}): {exc}", file=sys.stderr)

    deadline = time.monotonic() + timeout
    for name, proc in processes:
        if proc.poll() is not None:
            continue
        remaining = max(0.0, deadline - time.monotonic())
        try:
            proc.wait(timeout=remaining)
        except subprocess.TimeoutExpired:
            print(
                f"  Force-killing {name} process (PID {proc.pid}) after {timeout:.1f}s timeout...",
                file=sys.stderr,
            )
            try:
                proc.kill()
                proc.wait(timeout=2.0)
            except (OSError, subprocess.TimeoutExpired) as exc:
                print(
                    f"  Failed to kill {name} process (PID {proc.pid}): {exc}",
                    file=sys.stderr,
                )


def _normalize_exit_code(returncode: int) -> int:
    """Map negative POSIX signal codes to shell-style 128 + signal exit codes."""
    if returncode < 0:
        return 128 + (-returncode)
    return returncode


def run_services(
    services: Sequence[ServiceSpec],
    *,
    cwd: Path,
    poll_interval: float = 0.2,
    shutdown_timeout: float = 5.0,
) -> int:
    """Start and supervise child services until one exits or a stop signal arrives."""
    processes: list[tuple[str, subprocess.Popen[str]]] = []
    stop_requested = False

    def _handle_signal(_signum: int, _frame: object) -> None:
        nonlocal stop_requested
        stop_requested = True

    prev_sigint = signal.getsignal(signal.SIGINT)
    signal.signal(signal.SIGINT, _handle_signal)
    prev_sigterm = None
    if hasattr(signal, "SIGTERM"):
        prev_sigterm = signal.getsignal(signal.SIGTERM)
        signal.signal(signal.SIGTERM, _handle_signal)

    env = os.environ.copy()

    try:
        for name, cmd in services:
            try:
                proc = subprocess.Popen(cmd, cwd=cwd, env=env, text=True)  # nosec B603 - fixed argv, no shell
            except OSError as exc:
                print(
                    f"Error: failed to start '{name}' ({' '.join(cmd)}): {exc}",
                    file=sys.stderr,
                )
                terminate_processes(processes, timeout=shutdown_timeout)
                return 1
            processes.append((name, proc))

        print("\n✨ All services running! Press Ctrl+C to terminate all processes.\n")

        while not stop_requested:
            for name, proc in processes:
                poll = proc.poll()
                if poll is not None:
                    print(
                        f"⚠️ Service '{name}' exited with status {poll}; "
                        "stopping remaining services."
                    )
                    others = [(n, p) for n, p in processes if p is not proc]
                    terminate_processes(others, timeout=shutdown_timeout)
                    return _normalize_exit_code(poll)
            time.sleep(poll_interval)

        print("\n🛑 Shutting down development services...")
        terminate_processes(processes, timeout=shutdown_timeout)
        print("✓ All dev services stopped.")
        return 0
    except KeyboardInterrupt:
        print("\n🛑 Shutting down development services...")
        terminate_processes(processes, timeout=shutdown_timeout)
        print("✓ All dev services stopped.")
        return 0
    finally:
        signal.signal(signal.SIGINT, prev_sigint)
        if hasattr(signal, "SIGTERM") and prev_sigterm is not None:
            signal.signal(signal.SIGTERM, prev_sigterm)


def main() -> int:
    print("🚀 Starting django-lightning multi-service development environment...")
    base_dir = Path(__file__).resolve().parent.parent

    services: list[ServiceSpec] = [
        ("API", [sys.executable, "manage.py", "runbolt", "--dev"]),
        ("WORKER", [sys.executable, "-m", "saq", "app.tasks.settings"]),
    ]
    print("  ⚡ Launching Bolt API Dev Server (manage.py runbolt --dev)...")
    print("  📦 Launching SAQ Async Background Worker (python -m saq app.tasks.settings)...")
    return run_services(services, cwd=base_dir)


if __name__ == "__main__":
    raise SystemExit(main())
