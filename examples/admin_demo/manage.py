#!/usr/bin/env python
"""Management utility for the Lightning Admin demo project."""

from __future__ import annotations

import os
import sys
from pathlib import Path


def main() -> None:
    repo_root = str(Path(__file__).resolve().parent.parent.parent)
    if repo_root not in sys.path:
        sys.path.insert(0, repo_root)
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "examples.admin_demo.settings")
    from django.core.management import execute_from_command_line

    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()
