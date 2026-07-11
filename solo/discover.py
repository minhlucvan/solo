"""Module scout — discover ``modules/*/solo.yaml`` directories and return
a dependency-ordered list.

Called by agents and workflows via ``uv run solo-scout <project-root>``.
Outputs JSON to stdout.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import yaml


def discover(project_root: Path) -> list[dict]:
    """Scan ``modules/`` for sub-directories containing ``solo.yaml``.

    Returns a list of module descriptors sorted by their dependency graph
    (leaf modules first, dependents after).  Each descriptor::

        {"name": "core", "path": "…/modules/core", "toolchain": "py",
         "depends_on": [], "provides": ["…"], "consumes": ["…"]}
    """
    modules_dir = project_root / "modules"
    if not modules_dir.is_dir():
        return []

    raw: list[dict] = []
    for child in sorted(modules_dir.iterdir()):
        cfg_path = child / "solo.yaml"
        if not cfg_path.is_file():
            continue
        cfg = _load_yaml(cfg_path)
        mod = {
            "name": child.name,
            "path": str(child.resolve()),
            "toolchain": cfg.get("toolchain", "py"),
            "depends_on": list(cfg.get("depends_on", [])),
            "provides": _collect_interfaces(cfg, "provides"),
            "consumes": _collect_interfaces(cfg, "consumes"),
            "description": cfg.get("description", ""),
        }
        raw.append(mod)

    return _topological_sort(raw)


def _load_yaml(path: Path) -> dict:
    with path.open() as fh:
        return yaml.safe_load(fh) or {}


def _collect_interfaces(cfg: dict, key: str) -> list[str]:
    """Pull interface identifiers from the config.

    ``solo.yaml`` may list interfaces directly under ``interfaces.{key}``::

        interfaces:
          provides: ["core::search"]
          consumes: ["api::query"]
    """
    return list(cfg.get("interfaces", {}).get(key, []))


def _topological_sort(modules: list[dict]) -> list[dict]:
    """Kahn's algorithm — modules with fewer deps first."""
    name_map = {m["name"]: m for m in modules}
    in_degree: dict[str, int] = {m["name"]: len(m["depends_on"]) for m in modules}
    # Build reverse dep index for cycle detection
    dependents: dict[str, list[str]] = {m["name"]: [] for m in modules}
    for m in modules:
        for dep in m["depends_on"]:
            if dep in dependents:
                dependents[dep].append(m["name"])

    queue = [name for name, deg in in_degree.items() if deg == 0]
    ordered: list[dict] = []

    while queue:
        # Sort for determinism
        queue.sort()
        name = queue.pop(0)
        ordered.append(name_map[name])
        for dep_name in dependents.get(name, []):
            in_degree[dep_name] -= 1
            if in_degree[dep_name] == 0:
                queue.append(dep_name)

    # Check for cycles
    if len(ordered) != len(modules):
        cycled = set(name_map.keys()) - {m["name"] for m in ordered}
        raise ValueError(
            f"Circular dependency detected among modules: {sorted(cycled)}"
        )

    return ordered


# ------------------------------------------------------------------ CLI


def run_scan(args: list[str]) -> None:
    """Entry point for ``solo-scout``."""
    root = Path(args[0]) if args else Path.cwd()
    result = discover(root)
    json.dump(result, sys.stdout, indent=2)
    sys.stdout.write("\n")
