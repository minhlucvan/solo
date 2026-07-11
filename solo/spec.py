"""solo-spec — the Solo spec-contract CLI (native OpenSpec implementation).

Python port of the former .claude/workflows/lib/solo-spec.js. Reimplements the
subset of OpenSpec commands that Solo workflows use, with byte-for-byte parity on
stdout/stderr/exit-codes so the workflow call sites behave identically.

All commands operate on the ``.solo/spec/`` directory in the current working
dir — specs are distributed, so every module folder carries its own contract.

Usage:
    solo-spec init
    solo-spec new change <name>
    solo-spec validate <change> [--strict]
    solo-spec status --change <name> [--json]
    solo-spec list [--json]
    solo-spec archive <change> [-y]
    solo-spec instructions <artifact> --change <name> [--json]
"""

from __future__ import annotations

import json
import os
import re
import sys
from datetime import date
from typing import NoReturn, TypedDict


class ChangeInfo(TypedDict):
    changeRoot: str
    proposalPath: str | None
    designPath: str | None
    tasksPath: str | None
    uiPath: str | None
    specPaths: list[str]
    title: str
    name: str

# ─── Paths ──────────────────────────────────────────────────────────────


def _cwd() -> str:
    return os.getcwd()


def _openspec_dir() -> str:
    return os.path.join(_cwd(), ".solo", "spec")


def _changes_dir() -> str:
    return os.path.join(_openspec_dir(), "changes")


def _archive_dir() -> str:
    return os.path.join(_openspec_dir(), "changes", "archive")


def _specs_dir() -> str:
    return os.path.join(_openspec_dir(), "specs")


# ─── Helpers ────────────────────────────────────────────────────────────


def die(msg: str, code: int = 1) -> NoReturn:
    sys.stderr.write(f"error: {msg}\n")
    sys.exit(code)


def write_json_file(path: str, obj: object) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(json.dumps(obj, indent=2) + "\n")


def change_dir(name: str) -> str:
    return os.path.join(_changes_dir(), name)


def change_exists(name: str) -> bool:
    return os.path.exists(change_dir(name))


def find_changes() -> list[str]:
    changes = _changes_dir()
    if not os.path.exists(changes):
        return []
    return [
        d
        for d in os.listdir(changes)
        if os.path.isdir(os.path.join(changes, d)) and d != "archive"
    ]


def find_archive() -> list[str]:
    archive = _archive_dir()
    if not os.path.exists(archive):
        return []
    return [d for d in os.listdir(archive) if os.path.isdir(os.path.join(archive, d))]


def find_spec_files(root: str) -> list[str]:
    files: list[str] = []
    for entry in os.scandir(root):
        if entry.is_dir():
            files.extend(find_spec_files(entry.path))
        elif entry.name.endswith(".md"):
            files.append(entry.path)
    return files


def change_info(name: str) -> ChangeInfo | None:
    directory = change_dir(name)
    if not os.path.exists(directory):
        return None
    proposal_path = os.path.join(directory, "proposal.md")
    design_path = os.path.join(directory, "design.md")
    ui_path = os.path.join(directory, "ui.md")
    tasks_path = os.path.join(directory, "tasks.md")
    specs_dir = os.path.join(directory, "specs")
    spec_files = (
        [os.path.relpath(f, directory) for f in find_spec_files(specs_dir)]
        if os.path.exists(specs_dir)
        else []
    )
    title = name
    if os.path.exists(proposal_path):
        with open(proposal_path, encoding="utf-8") as fh:
            content = fh.read()
        lines = content.split("\n")
        start_idx = 0
        if lines and lines[0].strip() == "---":
            end_idx = next(
                (i for i, ln in enumerate(lines) if i > 0 and ln.strip() == "---"), -1
            )
            start_idx = end_idx + 1 if end_idx != -1 else 0
        for i in range(start_idx, len(lines)):
            line = lines[i].strip()
            if line.startswith("# "):
                title = re.sub(r"^#\s*", "", line).strip()
                break
    return {
        "changeRoot": directory,
        "proposalPath": proposal_path if os.path.exists(proposal_path) else None,
        "designPath": design_path if os.path.exists(design_path) else None,
        "tasksPath": tasks_path if os.path.exists(tasks_path) else None,
        "uiPath": ui_path if os.path.exists(ui_path) else None,
        "specPaths": spec_files,
        "title": title,
        "name": name,
    }


# ─── Validate ───────────────────────────────────────────────────────────


def validate_change(name: str, strict: bool) -> None:
    info = change_info(name)
    if not info:
        die(f'change "{name}" not found')
    assert info is not None
    errors: list[str] = []
    warnings: list[str] = []

    if not info["proposalPath"]:
        errors.append("missing proposal.md")
    if not info["designPath"]:
        warnings.append("missing design.md (optional but recommended)")
    if not info["uiPath"]:
        warnings.append("missing ui.md (optional — only needed for UI changes)")
    if not info["tasksPath"]:
        errors.append("missing tasks.md")

    proposal_path = info["proposalPath"]
    if proposal_path:
        with open(proposal_path, encoding="utf-8") as fh:
            content = fh.read()
        if not content.startswith("---\n"):
            errors.append("proposal.md must start with --- frontmatter")
        else:
            end_idx = content.find("---\n", 4)
            if end_idx == -1:
                errors.append("proposal.md frontmatter not closed (no second ---)")

    valid_prefixes = ["# ADDED", "# MODIFIED", "# REMOVED", "# RENAMED"]
    for sp in info["specPaths"]:
        full_path = os.path.join(info["changeRoot"], sp)
        if not os.path.exists(full_path):
            continue
        with open(full_path, encoding="utf-8") as fh:
            content = fh.read()
        first_line = (content.strip().split("\n") or [""])[0]
        if strict:
            ok = any(first_line.startswith(p) for p in valid_prefixes)
            if not ok:
                errors.append(
                    f"{sp}: first line must start with one of: {', '.join(valid_prefixes)}"
                )

    for sp in info["specPaths"]:
        full_path = os.path.join(info["changeRoot"], sp)
        if not os.path.exists(full_path):
            continue
        with open(full_path, encoding="utf-8") as fh:
            content = fh.read()
        for line in content.split("\n"):
            m = re.match(r"^\*\*`([^`]+)`\*\*", line)
            if m:
                canonical_path = os.path.join(_specs_dir(), m.group(1))
                if not os.path.exists(canonical_path):
                    warnings.append(
                        f'{sp}: references "{m.group(1)}" but canonical spec not '
                        f"found at {canonical_path}"
                    )

    if errors:
        for e in errors:
            sys.stderr.write(f"FAIL: {e}\n")
        for w in warnings:
            sys.stderr.write(f"WARN: {w}\n")
        die(f"validate: {len(errors)} error(s), {len(warnings)} warning(s)")
    for w in warnings:
        sys.stderr.write(f"WARN: {w}\n")
    sys.stdout.write(
        f"validate: ok ({len(info['specPaths'])} spec(s), {len(warnings)} warning(s))\n"
    )


# ─── Status / List ──────────────────────────────────────────────────────


def status_change(name: str) -> None:
    info = change_info(name)
    if not info:
        err = {"error": "not found", "change": name}
        sys.stdout.write(json.dumps(err, separators=(",", ":")) + "\n")
        return
    sys.stdout.write(json.dumps(info, separators=(",", ":")) + "\n")


def list_changes() -> None:
    payload = {"active": find_changes(), "archived": find_archive()}
    sys.stdout.write(json.dumps(payload, separators=(",", ":")) + "\n")


# ─── New change ─────────────────────────────────────────────────────────


def new_change(name: str | None) -> None:
    if not name:
        die("change name required")
    assert name is not None
    if change_exists(name):
        die(f'change "{name}" already exists')
    directory = change_dir(name)
    os.makedirs(os.path.join(directory, "specs"), exist_ok=True)
    os.makedirs(os.path.join(directory, "review"), exist_ok=True)
    with open(os.path.join(directory, "proposal.md"), "w", encoding="utf-8") as fh:
        fh.write(f'---\nname: "{name}"\n---\n\n# {name}\n\n')
    with open(os.path.join(directory, "design.md"), "w", encoding="utf-8") as fh:
        fh.write(f"# Design — {name}\n\n")
    with open(os.path.join(directory, "tasks.md"), "w", encoding="utf-8") as fh:
        fh.write(f"# Tasks — {name}\n\n")
    sys.stdout.write(f"created change: {name}\n")


# ─── Archive ────────────────────────────────────────────────────────────


def archive_change(name: str) -> None:
    if not change_exists(name):
        die(f'change "{name}" not found')
    src = change_dir(name)
    dest = os.path.join(_archive_dir(), f"{date.today().isoformat()}-{name}")
    if os.path.exists(dest):
        die(f"archive target already exists: {dest}")
    os.makedirs(_archive_dir(), exist_ok=True)
    os.rename(src, dest)
    sys.stdout.write(f"archived: {name} -> {dest}\n")


# ─── Init ───────────────────────────────────────────────────────────────


def init_project() -> None:
    created: list[str] = []
    for d in ["specs", "changes", "changes/archive", "hooks", "templates"]:
        p = os.path.join(_openspec_dir(), d)
        if not os.path.exists(p):
            os.makedirs(p, exist_ok=True)
            created.append(f".solo/spec/{d}/")
    marker = os.path.join(_openspec_dir(), ".solo-spec.json")
    if not os.path.exists(marker):
        write_json_file(marker, {"version": 1})
        created.append(".solo/spec/.solo-spec.json")
    if created:
        sys.stdout.write(f"initialized .solo/spec/ ({', '.join(created)})\n")
    else:
        sys.stdout.write(".solo/spec/ already initialized\n")


# ─── Instructions ───────────────────────────────────────────────────────


def instructions(artifact: str, change_name: str) -> None:
    directory = change_dir(change_name)
    paths = {
        "proposal": os.path.join(directory, "proposal.md"),
        "design": os.path.join(directory, "design.md"),
        "ui": os.path.join(directory, "ui.md"),
        "tasks": os.path.join(directory, "tasks.md"),
    }
    result: dict[str, object] = {"change": change_name, "changeRoot": directory}
    if artifact in paths:
        result["path"] = paths[artifact]
    else:
        result["available"] = list(paths.keys())
    sys.stdout.write(json.dumps(result, separators=(",", ":")) + "\n")


# ─── Main ───────────────────────────────────────────────────────────────


def main(argv: list[str] | None = None) -> None:
    args = list(sys.argv[1:] if argv is None else argv)
    if not args:
        sys.stderr.write("Usage: solo-spec <command> [options]\n")
        sys.exit(1)

    cmd = args[0]
    if cmd == "init":
        init_project()
    elif cmd == "new":
        if len(args) < 2 or args[1] != "change":
            die("usage: solo-spec new change <name>")
        new_change(args[2] if len(args) > 2 else None)
    elif cmd == "validate":
        change_name = (
            args[1] if len(args) > 1 and not args[1].startswith("--") else None
        )
        if change_name is None:
            change_name = args[2] if len(args) > 2 else None
        strict = "--strict" in args
        if not change_name:
            die("usage: solo-spec validate <change> [--strict]")
        validate_change(change_name, strict)
    elif cmd == "status":
        change_name = args[args.index("--change") + 1] if "--change" in args else None
        if not change_name:
            die("usage: solo-spec status --change <name>")
        status_change(change_name)
    elif cmd == "list":
        list_changes()
    elif cmd == "archive":
        change_name = args[1] if len(args) > 1 else None
        if not change_name:
            die("usage: solo-spec archive <change> [-y]")
        archive_change(change_name)
    elif cmd == "instructions":
        artifact = args[1] if len(args) > 1 else None
        change_name = args[args.index("--change") + 1] if "--change" in args else None
        if not artifact or not change_name:
            die("usage: solo-spec instructions <artifact> --change <name>")
        instructions(artifact, change_name)
    else:
        die(f"unknown command: {cmd}")


if __name__ == "__main__":
    main()
