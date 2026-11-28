#!/usr/bin/env python3
"""Keep each lockfile's own-package version in step with its manifest.

A release bumps the version in `pyproject.toml` and in the Cargo manifests. The
lockfiles record those same versions for the workspace's own packages, and every
locked build (`uv sync --frozen`, `cargo build --locked`, `cargo publish --locked`)
fails if they disagree. The release tooling runs this script after stamping the
manifests so the lockfiles are committed consistent, without needing cargo or uv
in the release container.

    python scripts/sync-lock-versions.py           # rewrite lockfiles in place
    python scripts/sync-lock-versions.py --check   # exit 1 if any is out of step

Only the entries of the project's own packages are touched; no dependency is
re-resolved.
"""

from __future__ import annotations

import re
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# (manifest, table holding name/version, lockfile)
TARGETS = [
    ("pyproject.toml", "project", "uv.lock"),
    ("cli/Cargo.toml", "package", "cli/Cargo.lock"),
    ("rust_core/crates/rust_core_pyo3/Cargo.toml", "package", "rust_core/Cargo.lock"),
]


def sync(manifest: Path, table: str, lockfile: Path, check: bool) -> bool:
    """Return True if the lockfile already matched (or was absent)."""
    if not manifest.exists() or not lockfile.exists():
        return True
    package = tomllib.loads(manifest.read_text(encoding="utf-8"))[table]
    name, version = package["name"], package["version"]

    pattern = re.compile(
        r'(\[\[package\]\]\nname = "' + re.escape(name) + r'"\nversion = ")([^"]+)(")'
    )
    text = lockfile.read_text(encoding="utf-8")
    match = pattern.search(text)
    if match is None:
        raise SystemExit(f"{lockfile}: no entry for package '{name}'")
    if match.group(2) == version:
        return True
    if check:
        print(f"{lockfile}: '{name}' is {match.group(2)}, manifest says {version}")
        return False
    lockfile.write_text(pattern.sub(rf"\g<1>{version}\g<3>", text, count=1), encoding="utf-8")
    print(f"{lockfile}: '{name}' {match.group(2)} -> {version}")
    return True


def main() -> int:
    check = "--check" in sys.argv[1:]
    results = [sync(ROOT / m, table, ROOT / lock, check) for m, table, lock in TARGETS]
    if check and not all(results):
        print("Run `python scripts/sync-lock-versions.py` and commit the lockfiles.")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
