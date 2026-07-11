"""Status aggregator — read all ``modules/*/.solo/state.json`` and render
a unified project dashboard.

Called via ``uv run solo-status <project-root>``.
Outputs JSON for agent consumption and a human-readable text summary.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from solo.state import SoloState, ModuleState
from solo.discover import discover


def aggregate(project_root: Path) -> dict:
    """Aggregate all module states plus the parent state into one view.

    Returns::

        {"phase": "develop", "modules": [...], "overall_progress": 0.45,
         "blocked_modules": [], "pending_modules": [], "done_modules": [],
         "active_phase": null}
    """
    parent_state_path = project_root / ".solo" / "state.json"
    parent = SoloState.from_file(parent_state_path)

    modules = discover(project_root)
    module_statuses: list[dict] = []
    total_changes = 0
    shipped_changes = 0
    blocked = []
    pending = []
    done_list = []

    for mod in modules:
        mod_state_path = Path(mod["path"]) / ".solo" / "state.json"
        mod_state = SoloState.from_file(mod_state_path)

        shipped = mod_state.timeline[-1].status in ("done", "approved") if mod_state.timeline else False
        is_blocked = any(
            r.status == "blocked" for r in mod_state.timeline
        ) or mod_state.modules.get(mod["name"], ModuleState()).status == "blocked"
        is_pending = all(r.status == "pending" for r in mod_state.timeline) if mod_state.timeline else True

        if is_blocked:
            blocked.append(mod["name"])
        elif shipped:
            done_list.append(mod["name"])
        elif is_pending:
            pending.append(mod["name"])

        # Count changes
        archive_dir = Path(mod["path"]) / ".solo" / "spec" / "changes" / "archive"
        count_shipped = len(list(archive_dir.iterdir())) if archive_dir.is_dir() else 0
        changes_dir = Path(mod["path"]) / ".solo" / "spec" / "changes"
        count_total = count_shipped + (
            len([c for c in changes_dir.iterdir() if c.is_dir() and c.name.startswith("c")])
            if changes_dir.is_dir() else 0
        )

        total_changes += count_total
        shipped_changes += count_shipped

        module_statuses.append({
            "name": mod["name"],
            "phase": mod_state.phase,
            "status": _module_overall_status(mod_state),
            "timeline": [(r.name, r.status) for r in mod_state.timeline],
            "total_changes": count_total,
            "shipped_changes": count_shipped,
        })

    overall = (shipped_changes / total_changes * 100) if total_changes else 0.0

    return {
        "phase": parent.phase,
        "modules": module_statuses,
        "overall_progress": round(overall, 1),
        "blocked_modules": blocked,
        "pending_modules": pending,
        "done_modules": done_list,
        "active_phase": parent.subphase or parent.phase,
    }


def _module_overall_status(state: SoloState) -> str:
    if state.is_complete:
        return "done"
    if any(r.status == "blocked" for r in state.timeline):
        return "blocked"
    if any(r.status in ("in_progress",) for r in state.timeline):
        return "in_progress"
    if all(r.status == "pending" for r in state.timeline) if state.timeline else True:
        return "pending"
    return "in_progress"


def format_text(data: dict) -> str:
    """Render a human-readable status report."""
    lines = [
        f"Solo Status — Phase: {data['phase']}",
        f"Progress: {data['overall_progress']}% ({len(data['done_modules'])}/{len(data['modules'])} modules)",
        "",
    ]
    if data["blocked_modules"]:
        lines.append(f"Blocked: {', '.join(data['blocked_modules'])}")
    if data["pending_modules"]:
        lines.append(f"Pending: {', '.join(data['pending_modules'])}")
    lines.append("")
    for mod in data["modules"]:
        status_ch = {
            "done": "✅",
            "blocked": "🔴",
            "in_progress": "🔄",
            "pending": "⏳",
        }.get(mod["status"], "⏳")
        lines.append(
            f"  {status_ch} {mod['name']}: {mod['status']}  "
            f"({mod['shipped_changes']}/{mod['total_changes']} changes)  "
            f"phase={mod['phase']}"
        )
    return "\n".join(lines)


def run_status(args: list[str]) -> None:
    root = Path(args[0]) if args else Path.cwd()
    data = aggregate(root)
    # Always emit JSON for agents
    json.dump(data, sys.stdout, indent=2)
    sys.stdout.write("\n")
