#!/usr/bin/env python3
"""Vendor the pinned Alacris builds and the typeface Lightning Admin ships with.

The admin serves its JavaScript and its font as static files of the
``django_lightning`` package: no CDN, no bundler and no import map (an inline
import map would need a CSP exception). This script downloads the published npm
tarballs, verifies them against the registry integrity hashes pinned below,
copies the prebuilt ES modules and rewrites the one bare specifier
(``@alacris/core``) to a relative path so the browser can load them as they are.

Apache ECharts (the chart library, loaded only by pages that show a chart) is
taken the same way, as its single prebuilt ES module.

It also downloads Google Sans Flex (the Material 3 typeface, SIL Open Font
License) as two WOFF2 subsets, Latin and Latin Extended, each verified against a
pinned SHA-256. Other scripts fall back to the system font.

Usage::

    python scripts/vendor_alacris.py            # refresh the vendored files
    python scripts/vendor_alacris.py --check    # fail if they differ (CI)

To upgrade, change the versions and hashes in ``PACKAGES`` (``npm view
@alacris/ui@<version> dist.integrity``) or ``FONT_FILES`` and run the script
again.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import io
import json
import sys
import tarfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEST = ROOT / "django_lightning" / "static" / "lightning_admin" / "vendor"

REGISTRY = "https://registry.npmjs.org"

# name -> (version, sha512 integrity, folder under vendor/, files under package/dist)
# An empty tuple of files means every .js file in dist/.
PACKAGES: dict[str, tuple[str, str, str, tuple[str, ...]]] = {
    "@alacris/core": (
        "0.12.0",
        "sha512-iE95EmlXssKt16CGMahq7VanDt9L2mUhbqUPJw0Hzvv/kslOTddSANnhCRpmVP94Bd8MWs9o5vS8WBZIb+Q0Jw==",
        "alacris/core",
        ("alacris.js", "store.js", "context.js"),
    ),
    "@alacris/ui": (
        "0.14.1",
        "sha512-EnQPrxW1GbnNQKroUk/P/y+vlYaNRS5teCEe2RpCHwsBOU8fyd7fz99tXuZORohQ4FrnfyzjT9uKyQJ6vHhkRA==",
        "alacris/ui",
        (),
    ),
    "echarts": (
        "6.1.0",
        "sha512-q0yaFPggC9FUdsWH4blavRWFmxdrIodbkoKNAjJudAI6CA9gNPxHtV2RcZNEepZVlk4yvBYkOkbk6HIVpIyHZA==",
        "echarts",
        ("echarts.esm.min.js",),
    ),
}

# Licence files copied next to each package's modules.
LEGAL = ("LICENSE", "NOTICE")

# Google Sans Flex, variable weight 400-700: path under vendor/ -> (URL, sha256).
# The unicode ranges of the two subsets are declared in admin.css.
_GSTATIC = "https://fonts.gstatic.com/s/googlesansflex/v27/"
_FONT = "t5tQIQcYNIWbFgDgAAzZ34auoVyXkJCOvoOmPWNbN5hF8Ju1x5tKByN2l9sI40swNJwakXdYAZzz0jbnDY"
FONT_FILES: dict[str, tuple[str, str]] = {
    "fonts/google-sans-flex/latin.woff2": (
        f"{_GSTATIC}{_FONT}atsRTyqTU.woff2",
        "23b0542994455a3f2ee2ccba25b205a77f40e205b103c0384367ae1897649191",
    ),
    "fonts/google-sans-flex/latin-ext.woff2": (
        f"{_GSTATIC}{_FONT}itsRTyqTXCDA.woff2",
        "c038416b0295381b4ddf712a6b677b9f3f15c6221a79cbe8d0d5da1fd573b4b4",
    ),
    "fonts/google-sans-flex/OFL.txt": (
        "https://raw.githubusercontent.com/googlefonts/googlesans-flex/main/OFL.txt",
        "831b6e041705873c3e6efb18c4c96202bc41c8be42a456d3d26c47abf14816d0",
    ),
}

# The UI build imports the core by package name. Both live side by side here.
BARE_CORE = 'from"@alacris/core"'
RELATIVE_CORE = 'from"../core/alacris.js"'


def _download(name: str, version: str, integrity: str) -> bytes:
    unscoped = name.split("/")[-1]
    url = f"{REGISTRY}/{name}/-/{unscoped}-{version}.tgz"
    if not url.startswith("https://"):
        raise SystemExit(f"Refusing non-HTTPS registry URL: {url}")
    with urllib.request.urlopen(url, timeout=60) as response:  # noqa: S310
        data = response.read()
    algorithm, _, expected = integrity.partition("-")
    digest = base64.b64encode(hashlib.new(algorithm, data).digest()).decode()
    if digest != expected:
        raise SystemExit(f"Integrity check failed for {name}@{version}")
    return data


def _fetch(url: str, sha256: str) -> bytes:
    if not url.startswith("https://"):
        raise SystemExit(f"Refusing non-HTTPS URL: {url}")
    with urllib.request.urlopen(url, timeout=60) as response:  # noqa: S310
        data = response.read()
    if hashlib.sha256(data).hexdigest() != sha256:
        raise SystemExit(f"Checksum mismatch for {url}")
    return data


def _take(
    archive: tarfile.TarFile, folder: str, wanted: tuple[str, ...], files: dict[Path, bytes]
) -> None:
    """Copy the prebuilt modules and the licence of one package into ``files``."""
    for member in archive.getmembers():
        path = Path(member.name)
        handle = archive.extractfile(member) if member.isfile() else None
        if handle is None:
            continue
        if path.parent.as_posix() == "package" and path.name in LEGAL:
            files[Path(folder) / path.name] = handle.read()
            continue
        if path.parent.as_posix() != "package/dist" or path.suffix != ".js":
            continue
        if wanted and path.name not in wanted:
            continue
        text = handle.read().decode("utf-8")
        if folder == "alacris/ui":
            text = text.replace(BARE_CORE, RELATIVE_CORE)
            if "@alacris/core" in text.replace("/*! @alacris/", ""):
                raise SystemExit(f"Unrewritten bare import left in {path.name}")
        files[Path(folder) / path.name] = text.encode("utf-8")


def _collect() -> dict[Path, bytes]:
    """Return every vendored file as {path relative to DEST: content}."""
    files: dict[Path, bytes] = {}
    versions: dict[str, str] = {}
    for name, (version, integrity, folder, wanted) in PACKAGES.items():
        versions[name] = version
        with tarfile.open(fileobj=io.BytesIO(_download(name, version, integrity))) as archive:
            _take(archive, folder, wanted, files)
    files[Path("VERSIONS.json")] = (json.dumps(versions, indent=2) + "\n").encode()
    for rel, (url, sha256) in FONT_FILES.items():
        files[Path(rel)] = _fetch(url, sha256)
    return files


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    parser.add_argument("--check", action="store_true", help="verify instead of writing")
    args = parser.parse_args()

    files = _collect()
    if args.check:
        stale = [
            str(rel)
            for rel, content in files.items()
            if not (DEST / rel).is_file() or (DEST / rel).read_bytes() != content
        ]
        extra = [
            str(p.relative_to(DEST))
            for p in DEST.rglob("*")
            if p.is_file() and p.relative_to(DEST) not in files
        ]
        if stale or extra:
            print("Vendored files are out of date:", *stale, *extra, sep="\n  ")
            return 1
        print("Vendored files match the pinned packages and fonts.")
        return 0

    if DEST.exists():
        for old in sorted(DEST.rglob("*"), reverse=True):
            if old.is_file():
                old.unlink()
            else:
                old.rmdir()
    for rel, content in files.items():
        target = DEST / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content)
    total = sum(len(c) for c in files.values())
    print(f"Vendored {len(files)} files ({total / 1024:.0f} kB) into {DEST.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
