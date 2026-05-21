#!/usr/bin/env python3
"""Rewrite all commit dates from May 26 to May 21, 2026."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    env_filter = r"""
OLD="$GIT_AUTHOR_DATE"
NEW=$(echo "$OLD" | sed 's/2026-05-26/2026-05-21/g')
export GIT_AUTHOR_DATE="$NEW"
export GIT_COMMITTER_DATE="$NEW"
"""
    subprocess.run(
        ["git", "filter-branch", "-f", "--env-filter", env_filter, "HEAD"],
        cwd=ROOT,
        check=True,
    )
    print("Rewrote commit dates to May 21, 2026")


if __name__ == "__main__":
    main()
