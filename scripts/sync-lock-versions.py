#!/usr/bin/env python3
"""Keep files that repeat the release version in step with their source.

A release bumps the version in `pyproject.toml`, in the Cargo manifests and in
the Kubernetes image component. Two kinds of file repeat those values:

- The lockfiles record the versions of the workspace's own packages, and every
  locked build (`uv sync --frozen`, `cargo build --locked`, `cargo publish
  --locked`) fails if they disagree.
- The Kubernetes workload manifests carry the image tag that
  `k8s/components/image` applies, so that each manifest is complete on its own.

The release tooling runs this script after stamping the version so everything is
committed consistent, without needing cargo, uv or kustomize in the release
container.

    python scripts/sync-lock-versions.py           # rewrite files in place
    python scripts/sync-lock-versions.py --check   # exit 1 if any is out of step

Only the project's own entries are touched; no dependency is re-resolved.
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

# The kustomize component that names the application image and its tag, and the
# manifests whose `image:` lines repeat it.
IMAGE_COMPONENT = "k8s/components/image/kustomization.yaml"
IMAGE_MANIFESTS = [
    "k8s/deployment.yaml",
    "k8s/deployment-worker.yaml",
    "k8s/migrate/job-migration.yaml",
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


def sync_image_tags(check: bool) -> bool:
    """Return True if every manifest already carried the component's image tag."""
    component = ROOT / IMAGE_COMPONENT
    if not component.exists():
        return True
    text = component.read_text(encoding="utf-8")
    name = re.search(r"^\s*-\s*name:\s*(\S+)\s*$", text, re.MULTILINE)
    tag = re.search(r"^\s*newTag:\s*[\"']?([^\"'\s]+)[\"']?\s*$", text, re.MULTILINE)
    if name is None or tag is None:
        raise SystemExit(f"{component}: expected an image `name` and `newTag`")
    image, wanted = name.group(1), tag.group(1)

    line = re.compile(r"^(\s*image:\s*)" + re.escape(image) + r"(?::(\S+))?[ \t]*$", re.MULTILINE)
    in_step = True
    for relative in IMAGE_MANIFESTS:
        manifest = ROOT / relative
        if not manifest.exists():
            continue
        body = manifest.read_text(encoding="utf-8")
        found = line.findall(body)
        if not found:
            raise SystemExit(f"{manifest}: no `image: {image}` line")
        stale = sorted({current or "(none)" for _, current in found if current != wanted})
        if not stale:
            continue
        if check:
            print(f"{manifest}: image tag is {', '.join(stale)}, {IMAGE_COMPONENT} says {wanted}")
            in_step = False
            continue
        manifest.write_text(line.sub(rf"\g<1>{image}:{wanted}", body), encoding="utf-8")
        print(f"{manifest}: image tag {', '.join(stale)} -> {wanted}")
    return in_step


def main() -> int:
    check = "--check" in sys.argv[1:]
    results = [sync(ROOT / m, table, ROOT / lock, check) for m, table, lock in TARGETS]
    results.append(sync_image_tags(check))
    if check and not all(results):
        print("Run `python scripts/sync-lock-versions.py` and commit the result.")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
