"""Interface auditor — validate a module's actual exports against its
interface contract spec.

Called via ``uv run solo-audit <module-dir> <interface-spec>``.
Reports compliance or violations as JSON.
"""

from __future__ import annotations

import ast
import json
import sys
from pathlib import Path


def audit_module(module_dir: Path, spec_path: Path) -> dict:
    """Validate that *module_dir*/* exports the functions declared in
    the interface spec at *spec_path*.

    Returns a dict with keys::

        {"ok": true/false, "exports_found": [...], "exports_missing": [...],
         "issues": [...]}
    """
    from solo.stubgen import parse_interface

    spec = parse_interface(spec_path)

    # Discover all public exports in the module's source tree
    src_dir = module_dir / "src"
    if not src_dir.is_dir():
        src_dir = module_dir  # fallback: module root is the source dir

    exported = _find_exports(src_dir)

    expected = {f"{fn.name}" for fn in spec.functions}
    found = expected & exported
    missing = expected - exported

    issues: list[str] = []
    if missing:
        issues.append(f"Missing exports (expected by interface spec): {sorted(missing)}")

    return {
        "ok": len(missing) == 0,
        "module": module_dir.name,
        "spec": spec.name,
        "spec_version": spec.version,
        "exports_found": sorted(found),
        "exports_missing": sorted(missing) if missing else None,
        "issues": issues,
    }


def _find_exports(root: Path) -> set[str]:
    """Walk *root* for Python files and collect all top-level function
    and class names whose names don't start with ``_``."""
    exports: set[str] = set()
    for py_file in root.rglob("*.py"):
        if py_file.name.startswith("_"):
            continue
        try:
            tree = ast.parse(py_file.read_text())
        except SyntaxError:
            continue
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                if not node.name.startswith("_"):
                    exports.add(node.name)
    return exports


def run_audit(args: list[str]) -> None:
    if len(args) < 2:
        print("Usage: solo-audit <module-dir> <interface-spec.md>", file=sys.stderr)
        sys.exit(1)
    result = audit_module(Path(args[0]), Path(args[1]))
    json.dump(result, sys.stdout, indent=2)
    sys.stdout.write("\n")
    if not result["ok"]:
        sys.exit(1)
