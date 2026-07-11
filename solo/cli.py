"""CLI entry points for all solo-* tools.

Each function is registered in ``pyproject.toml [project.scripts]`` as a
console_scripts entry point, invoked as ``uv run solo-<tool> <args>``.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import typer

from solo.state import SoloState


# ---------------------------------------------------------------------------
# solo-state  —  Read/write/validate .solo/state.json
# ---------------------------------------------------------------------------

state_app = typer.Typer(name="solo-state", help="Manage .solo/state.json files", no_args_is_help=True)


@state_app.command()
def read(
    path: str = typer.Argument(".solo/state.json", help="Path to state file"),
):
    """Read and validate a .solo/state.json, emit as JSON."""
    p = Path(path)
    state = SoloState.from_file(p)
    json.dump(state.to_dict(), sys.stdout, indent=2)
    sys.stdout.write("\n")


@state_app.command()
def write(
    path: str = typer.Argument(".solo/state.json", help="Path to state file"),
    phase: str = typer.Option("init", "--phase", "-p", help="Phase name"),
    status: str = typer.Option("in_progress", "--status", "-s", help="Phase status"),
    note: str = typer.Option(None, "--note", "-n", help="Optional note"),
    project: str = typer.Option("", "--project", help="Project name"),
):
    """Create or update a .solo/state.json."""
    p = Path(path)
    state = SoloState.from_file(p)
    if project:
        state.project = project

    try:
        state.set_phase(phase, status, note=note)  # type: ignore[arg-type]
        state.write(p)
        json.dump({"ok": True, "path": str(p), "phase": phase, "status": status}, sys.stdout)
    except ValueError as exc:
        json.dump({"ok": False, "error": str(exc)}, sys.stdout)
        sys.exit(1)
    sys.stdout.write("\n")


@state_app.command()
def enter(
    path: str = typer.Argument(".solo/state.json"),
    phase: str = typer.Argument(..., help="Phase to enter"),
):
    """Enter a phase (marks it in_progress)."""
    p = Path(path)
    state = SoloState.from_file(p)
    try:
        state.enter_phase(phase)  # type: ignore[arg-type]
        state.write(p)
        json.dump({"ok": True, "phase": phase, "status": "in_progress"}, sys.stdout)
    except ValueError as exc:
        json.dump({"ok": False, "error": str(exc)}, sys.stdout)
        sys.exit(1)
    sys.stdout.write("\n")


@state_app.command()
def complete(
    path: str = typer.Argument(".solo/state.json"),
    phase: str = typer.Argument(..., help="Phase to complete"),
    status: str = typer.Option("done", "--status", "-s"),
    note: str = typer.Option(None, "--note", "-n"),
):
    """Mark a phase complete."""
    p = Path(path)
    state = SoloState.from_file(p)
    try:
        state.complete_phase(phase, status, note=note)  # type: ignore[arg-type]
        state.write(p)
        json.dump({"ok": True, "phase": phase, "status": status}, sys.stdout)
    except ValueError as exc:
        json.dump({"ok": False, "error": str(exc)}, sys.stdout)
        sys.exit(1)
    sys.stdout.write("\n")


@state_app.command()
def gate_approve(
    path: str = typer.Argument(".solo/state.json"),
    gate: str = typer.Argument(..., help="Gate name"),
):
    """Record a user gate approval."""
    p = Path(path)
    state = SoloState.from_file(p)
    state.gate_approve(gate)
    state.write(p)
    json.dump({"ok": True, "gate": gate}, sys.stdout)
    sys.stdout.write("\n")


def state(args: list[str] | None = None) -> None:
    """Entry point for ``solo-state``."""
    state_app(args)


# ---------------------------------------------------------------------------
# solo-scout  —  Discover modules
# ---------------------------------------------------------------------------

scout_app = typer.Typer(name="solo-scout")


@scout_app.callback(invoke_without_command=True)
def scout_cmd(
    ctx: typer.Context,
    project: str = typer.Argument(".", help="Project root directory"),
):
    from solo.discover import discover

    result = discover(Path(project))
    json.dump(result, sys.stdout, indent=2)
    sys.stdout.write("\n")


def scout(args: list[str] | None = None) -> None:
    scout_app(args)


# ---------------------------------------------------------------------------
# solo-deps  —  Dependency-ordered module list
# ---------------------------------------------------------------------------

deps_app = typer.Typer(name="solo-deps")


@deps_app.callback(invoke_without_command=True)
def deps_cmd(
    ctx: typer.Context,
    project: str = typer.Argument(".", help="Project root directory"),
):
    from solo.deps import sort_modules

    result = sort_modules(Path(project))
    json.dump(result, sys.stdout, indent=2)
    sys.stdout.write("\n")


def deps(args: list[str] | None = None) -> None:
    deps_app(args)


# ---------------------------------------------------------------------------
# solo-status  —  Aggregate status
# ---------------------------------------------------------------------------

status_app = typer.Typer(name="solo-status")


@status_app.callback(invoke_without_command=True)
def status_cmd(
    ctx: typer.Context,
    project: str = typer.Argument(".", help="Project root directory"),
):
    from solo.status import aggregate

    result = aggregate(Path(project))
    json.dump(result, sys.stdout, indent=2)
    sys.stdout.write("\n")


def status(args: list[str] | None = None) -> None:
    status_app(args)


# ---------------------------------------------------------------------------
# solo-stub  —  Generate stub from interface spec
# ---------------------------------------------------------------------------

stub_app = typer.Typer(name="solo-stub")


@stub_app.callback(invoke_without_command=True)
def stub_cmd(
    ctx: typer.Context,
    spec: str = typer.Argument(..., help="Interface spec markdown file"),
    output: str = typer.Option(None, "--output", "-o", help="Output directory"),
):
    from solo.stubgen import run_stub

    run_stub([spec] + ([output] if output else []))


def stub(args: list[str] | None = None) -> None:
    stub_app(args)


# ---------------------------------------------------------------------------
# solo-audit  —  Interface compliance audit
# ---------------------------------------------------------------------------

audit_app = typer.Typer(name="solo-audit")


@audit_app.callback(invoke_without_command=True)
def audit_cmd(
    ctx: typer.Context,
    module_dir: str = typer.Argument(..., help="Module directory"),
    spec: str = typer.Argument(..., help="Interface spec markdown file"),
):
    from solo.audit import audit_module

    result = audit_module(Path(module_dir), Path(spec))
    json.dump(result, sys.stdout, indent=2)
    sys.stdout.write("\n")
    if not result["ok"]:
        raise typer.Exit(1)


def audit(args: list[str] | None = None) -> None:
    audit_app(args)


# ---------------------------------------------------------------------------
# solo-count  —  Count shipped vs pending changes in a module
# ---------------------------------------------------------------------------

count_app = typer.Typer(name="solo-count")


@count_app.callback(invoke_without_command=True)
def count_cmd(
    ctx: typer.Context,
    module_dir: str = typer.Argument(".", help="Module directory"),
):
    p = Path(module_dir)
    archive_dir = p / ".solo" / "spec" / "changes" / "archive"
    shipped = len(list(archive_dir.iterdir())) if archive_dir.is_dir() else 0
    changes_dir = p / ".solo" / "spec" / "changes"
    pending = 0
    if changes_dir.is_dir():
        pending = len([c for c in changes_dir.iterdir() if c.is_dir() and c.name.startswith("c")])
    json.dump({
        "shipped": shipped,
        "pending": pending,
        "total": shipped + pending,
    }, sys.stdout, indent=2)
    sys.stdout.write("\n")


def count(args: list[str] | None = None) -> None:
    count_app(args)


# ---------------------------------------------------------------------------
# solo-spec  —  Spec-contract CLI (native OpenSpec implementation)
# ---------------------------------------------------------------------------


def spec(args: list[str] | None = None) -> None:
    from solo.spec import main

    main(args)


# ---------------------------------------------------------------------------
# solo-gate  —  Per-toolchain gate resolver (native, config-optional)
# ---------------------------------------------------------------------------


def gate(args: list[str] | None = None) -> None:
    from solo.gate import main

    main(args)


# ---------------------------------------------------------------------------
# solo-template  —  Task-planning template manager
# ---------------------------------------------------------------------------


def template(args: list[str] | None = None) -> None:
    from solo.templates import main

    main(args)


# ---------------------------------------------------------------------------
# solo-tags  —  Deterministic tag-driven skill/hook resolution
# ---------------------------------------------------------------------------


def tags(args: list[str] | None = None) -> None:
    from solo.tags import main

    main(args)
