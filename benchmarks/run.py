"""Run the benchmark suite and print a Markdown report.

    uv sync --group bench
    uv run python benchmarks/run.py                      # SQLite, one server process
    DATABASE_URL=postgres://... uv run python benchmarks/run.py --processes 4   # Linux

Requires the `oha` load generator on PATH (https://github.com/hatoo/oha), or pass
`--oha /path/to/oha`. A compiled load generator keeps the client from being the
bottleneck, which a Python client would be.

What it does: seeds a table, starts the server with DEBUG off, warms each endpoint
up, measures it for a fixed duration, and reports throughput and latency
percentiles together with the hardware, versions and exact parameters. Every
request must return HTTP 200 or the run is reported as failed.

Read the numbers as a comparison between code paths on one machine, not as a
capacity figure: client and server share the same host here.
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import secrets
import shutil
import signal
import socket
import subprocess  # nosec B404 - launches the local server and load generator
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

SCENARIOS = [
    ("No database (server baseline)", "/bench/plaintext"),
    ("Page of 20 rows", "/bench/{path}/items?limit=20"),
    ("Page of 100 rows", "/bench/{path}/items?limit=100"),
    ("Single row by primary key", "/bench/{path}/items/{pk}"),
]
PATHS = [
    ("drf", "DRF view (unchanged, Django fallback)"),
    ("orm", "django-bolt + ORM `.values()`"),
    ("native", "django-bolt + native engine"),
]


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def _run(cmd: list[str], env: dict[str, str], **kwargs) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, cwd=ROOT, env=env, check=True, **kwargs)  # nosec B603 - fixed argv, no shell


def _git_commit() -> str:
    git = shutil.which("git")
    if git is None:
        return "n/a"
    out = subprocess.run(  # nosec B603 - fixed argv, no shell
        [git, "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True, check=False
    )
    dirty = subprocess.run(  # nosec B603 - fixed argv, no shell
        [git, "status", "--porcelain"], cwd=ROOT, capture_output=True, text=True, check=False
    )
    suffix = " (with uncommitted changes)" if dirty.stdout.strip() else ""
    return (out.stdout.strip() or "n/a") + suffix


def _cpu() -> str:
    if platform.system() == "Darwin":
        sysctl = shutil.which("sysctl")
        if sysctl:
            out = subprocess.run(  # nosec B603 - fixed argv, no shell
                [sysctl, "-n", "machdep.cpu.brand_string"],
                capture_output=True,
                text=True,
                check=False,
            )
            return out.stdout.strip() or platform.processor()
    try:
        for line in Path("/proc/cpuinfo").read_text(encoding="utf-8").splitlines():
            if line.startswith("model name"):
                return line.split(":", 1)[1].strip()
    except OSError:
        pass
    return platform.processor() or platform.machine()


def _wait_ready(base_url: str, deadline_s: float = 60.0) -> None:
    deadline = time.monotonic() + deadline_s
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(f"{base_url}/bench/plaintext", timeout=1) as resp:  # noqa: S310  # nosec B310
                if resp.status == 200:
                    return
        except (urllib.error.URLError, OSError):
            time.sleep(0.25)
    raise SystemExit("Server did not become ready in time.")


def _body_size(url: str) -> int:
    with urllib.request.urlopen(url, timeout=10) as resp:  # noqa: S310 - fixed loopback URL  # nosec B310
        return len(resp.read())


def _measure(oha: str, url: str, duration: str, connections: int) -> dict:
    out = subprocess.run(  # nosec B603 - fixed argv, no shell
        [oha, "--no-tui", "--output-format", "json", "-z", duration, "-c", str(connections), url],
        capture_output=True,
        text=True,
        check=True,
    )
    report = json.loads(out.stdout)
    statuses = report.get("statusCodeDistribution", {})
    total = sum(statuses.values())
    ok = statuses.get("200", 0)
    percentiles = report["latencyPercentiles"]
    return {
        "rps": report["summary"]["requestsPerSec"],
        "p50_ms": percentiles["p50"] * 1000,
        "p99_ms": percentiles["p99"] * 1000,
        "ok": total > 0 and ok == total,
        "errors": total - ok,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--processes", type=int, default=1, help="Server processes.")
    parser.add_argument("--connections", type=int, default=64, help="Concurrent connections.")
    parser.add_argument("--duration", default="10s", help="Measured duration per endpoint.")
    parser.add_argument("--warmup", default="3s", help="Discarded warmup per endpoint.")
    parser.add_argument("--rows", type=int, default=10_000, help="Rows to seed.")
    parser.add_argument("--oha", default=shutil.which("oha"), help="Path to the oha binary.")
    args = parser.parse_args()

    if not args.oha:
        raise SystemExit(
            "`oha` not found. Install it (https://github.com/hatoo/oha) or pass --oha."
        )

    port = _free_port()
    base_url = f"http://127.0.0.1:{port}"
    database_url = os.environ.get("DATABASE_URL") or f"sqlite:///{ROOT / '.bench-db.sqlite3'}"
    if database_url.startswith("sqlite") and platform.system() == "Darwin" and args.processes > 1:
        # Forked workers crash in Apple's system SQLite once the parent process has
        # opened the database (fork-without-exec is not supported by its logging
        # layer). Linux and PostgreSQL are unaffected.
        raise SystemExit(
            "SQLite with more than one server process is not usable on macOS. "
            "Pass --processes 1, or set DATABASE_URL to a PostgreSQL database."
        )
    env = {
        **os.environ,
        "DJANGO_SETTINGS_MODULE": "benchmarks.settings",
        # Production mode: no debug middleware, no response validation.
        "DEBUG": "0",
        "SECRET_KEY": secrets.token_urlsafe(48),
        "ALLOWED_HOSTS": "127.0.0.1,localhost",
        "DATABASE_URL": database_url,
        "SECURE_SSL_REDIRECT": "0",
        "LOG_LEVEL": "WARNING",
    }
    python = sys.executable

    _run([python, "manage.py", "migrate", "--noinput", "-v", "0"], env)
    _run(
        [python, "manage.py", "bench_seed", "--rows", str(args.rows)],
        env,
        stdout=subprocess.DEVNULL,
    )

    server = subprocess.Popen(  # nosec B603 - fixed argv, no shell
        [
            python,
            "manage.py",
            "runbolt",
            "--host",
            "127.0.0.1",
            "--port",
            str(port),
            "--processes",
            str(args.processes),
            "--no-admin",
        ],
        cwd=ROOT,
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )
    results: list[tuple[str, str, int, dict]] = []
    try:
        _wait_ready(base_url)
        # A primary key from the middle of the table.
        pk = args.rows // 2
        for title, template in SCENARIOS:
            variants = PATHS if "{path}" in template else [("", "django-bolt handler")]
            for path, label in variants:
                url = base_url + template.format(path=path, pk=pk)
                size = _body_size(url)
                _measure(args.oha, url, args.warmup, args.connections)
                results.append(
                    (title, label, size, _measure(args.oha, url, args.duration, args.connections))
                )
                print(f"measured {url}", file=sys.stderr)
    finally:
        os.killpg(server.pid, signal.SIGTERM) if hasattr(os, "killpg") else server.terminate()
        try:
            server.wait(timeout=15)
        except subprocess.TimeoutExpired:
            server.kill()
        if database_url.startswith("sqlite:///"):
            for suffix in ("", "-journal", "-wal", "-shm"):
                Path(database_url.removeprefix("sqlite:///") + suffix).unlink(missing_ok=True)

    from importlib.metadata import version

    backend = "PostgreSQL" if database_url.startswith("postgres") else "SQLite"
    print("## Benchmark report\n")
    print(f"- Date: {time.strftime('%Y-%m-%d', time.gmtime())}")
    print(f"- Commit: {_git_commit()}")
    print(f"- CPU: {_cpu()} ({os.cpu_count()} cores), OS: {platform.system()} {platform.release()}")
    print(
        f"- Python {platform.python_version()}, Django {version('django')}, "
        f"django-bolt {version('django-bolt')}"
    )
    print(
        f"- Database: {backend}, {args.rows:,} rows; server processes: {args.processes}; DEBUG off"
    )
    print(
        f"- Load: oha, {args.connections} connections, {args.duration} measured after "
        f"{args.warmup} warmup, client on the same host\n"
    )
    print("| Scenario | Code path | Response | Requests/s | p50 | p99 | vs DRF |")
    print("| :-- | :-- | --: | --: | --: | --: | --: |")
    baseline: dict[str, float] = {}
    failed = False
    for title, label, size, m in results:
        if label.startswith("DRF"):
            baseline[title] = m["rps"]
        ratio = f"{m['rps'] / baseline[title]:.1f}x" if title in baseline else "-"
        note = "" if m["ok"] else f" ({m['errors']} non-200!)"
        failed = failed or not m["ok"]
        print(
            f"| {title} | {label} | {size:,} B | {m['rps']:,.0f}{note} | "
            f"{m['p50_ms']:.2f} ms | {m['p99_ms']:.2f} ms | {ratio} |"
        )
    if failed:
        raise SystemExit("Some requests did not return HTTP 200; the report above is not valid.")


if __name__ == "__main__":
    main()
