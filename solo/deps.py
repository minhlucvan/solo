"""Dependency sorter — topological sort of modules based on dependency graph.

Called via ``uv run solo-deps <project-root>``.
Outputs JSON array of module names in dependency order.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from solo.discover import discover


def sort_modules(project_root: Path) -> list[str]:
    """Return module names in topological order (dependencies first)."""
    modules = discover(project_root)
    return [m["name"] for m in modules]


def run_deps(args: list[str]) -> None:
    root = Path(args[0]) if args else Path.cwd()
    result = sort_modules(root)
    json.dump(result, sys.stdout, indent=2)
    sys.stdout.write("\n")
