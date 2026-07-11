"""solo-tags — deterministic tag-driven skill and hook resolution.

Python port of tag-resolver.js. Tasks/units carry tags (ui, backend, db, api,
config, ...); skills and hooks declare which tags they apply to in YAML
frontmatter; this module resolves the intersection at runtime.

Matching rules:
  - A skill/hook with NO tags → UNIVERSAL (always returned)
  - A skill/hook WITH tags → ALL its tags must be present on the unit (AND)
  - Multiple skills/hooks matching → ALL are returned (OR across results)
  - classify_tags() infers tags from file paths via path-prefix mappings

Usage:
    solo-tags classify <file> [<file> ...] [--json]        # (with a mappings config)
    solo-tags skills --tags a,b --dirs d1,d2 [--json]
    solo-tags hooks <event> --tags a,b --dirs d1,d2 [--json]
"""

from __future__ import annotations

import json
import os
import sys

CORE_TAGS = [
    "ui",
    "frontend",
    "backend",
    "api",
    "db",
    "data",
    "auth",
    "security",
    "config",
    "docs",
    "infra",
    "test",
    "migration",
    "cli",
    "design",
]


def parse_frontmatter(file_path: str) -> dict | None:
    """Parse YAML frontmatter from a markdown file; None if no valid block."""
    try:
        with open(file_path, encoding="utf-8") as fh:
            content = fh.read()
    except OSError:
        return None
    if not content.startswith("---"):
        return None
    end_idx = content.find("---", 3)
    if end_idx == -1:
        return None
    raw = content[3:end_idx].strip()
    result: dict = {}
    for line in raw.split("\n"):
        colon_idx = line.find(":")
        if colon_idx == -1:
            continue
        key = line[:colon_idx].strip()
        val = line[colon_idx + 1 :].strip()
        if val.startswith("[") and val.endswith("]"):
            result[key] = [s.strip() for s in val[1:-1].split(",") if s.strip()]
        else:
            result[key] = val
    return result


def tags_match(unit_tags: list[str] | None, required_tags: list[str] | None) -> bool:
    if not required_tags:
        return True  # universal
    if not unit_tags:
        return False  # unit has no tags, but hook/skill requires some
    return all(t in unit_tags for t in required_tags)


def find_skill_files(dirs: list[str]) -> list[str]:
    files: list[str] = []
    for dir_ in dirs:
        if not os.path.exists(dir_):
            continue
        try:
            entries = list(os.scandir(dir_))
        except OSError:
            continue
        for entry in entries:
            if entry.is_dir():
                skill_path = os.path.join(entry.path, "SKILL.md")
                if os.path.exists(skill_path):
                    files.append(skill_path)
                files.extend(find_skill_files([entry.path]))
    return files


def find_hook_files(event: str, dirs: list[str]) -> list[str]:
    files: list[str] = []
    target = f"on-{event}.prompt.md"
    for dir_ in dirs:
        if not os.path.exists(dir_):
            continue
        try:
            entries = list(os.scandir(dir_))
        except OSError:
            continue
        for entry in entries:
            if entry.name == target:
                files.append(entry.path)
            if entry.is_dir():
                files.extend(find_hook_files(event, [entry.path]))
    return files


def resolve_skills(tags: list[str], skill_dirs: list[str]) -> list[dict]:
    results = []
    for file in find_skill_files(skill_dirs):
        fm = parse_frontmatter(file)
        if not fm:
            continue
        skill_tags = fm.get("tags") or []
        if tags_match(tags, skill_tags):
            results.append(
                {
                    "name": fm.get("name") or os.path.basename(os.path.dirname(file)),
                    "path": file,
                    "tags": skill_tags,
                }
            )
    return results


def resolve_hooks(event: str, tags: list[str], hook_dirs: list[str]) -> list[dict]:
    results = []
    for file in find_hook_files(event, hook_dirs):
        fm = parse_frontmatter(file)
        hook_tags = (fm.get("tags") if fm else None) or []
        if tags_match(tags, hook_tags):
            with open(file, encoding="utf-8") as fh:
                content = fh.read()
            if content.startswith("---"):
                end_idx = content.find("---", 3)
                if end_idx != -1:
                    content = content[end_idx + 3 :].strip()
            results.append({"file": file, "tags": hook_tags, "content": content})
    return results


def classify_tags(file_paths: list[str], tag_mappings: dict | None) -> list[str]:
    if not tag_mappings or not file_paths:
        return []
    tags: list[str] = []
    for fp in file_paths:
        for tag, mapping in tag_mappings.items():
            paths = mapping.get("paths") if isinstance(mapping, dict) else None
            if not paths:
                continue
            for prefix in paths:
                if fp.startswith(prefix) and tag not in tags:
                    tags.append(tag)
    return tags


# ─── CLI ────────────────────────────────────────────────────────────────


def _flag(args: list[str], name: str) -> str | None:
    i = args.index(name) if name in args else -1
    return args[i + 1] if i != -1 and i + 1 < len(args) else None


def _csv(value: str | None) -> list[str]:
    return [s.strip() for s in value.split(",")] if value else []


def main(argv: list[str] | None = None) -> None:
    args = list(sys.argv[1:] if argv is None else argv)
    cmd = args[0] if args else None
    tags = _csv(_flag(args, "--tags"))
    dirs = _csv(_flag(args, "--dirs"))

    if cmd == "skills":
        result: object = resolve_skills(tags, dirs)
    elif cmd == "hooks":
        event = next((a for a in args[1:] if not a.startswith("--")), "")
        result = resolve_hooks(event, tags, dirs)
    elif cmd == "classify":
        files = [a for a in args[1:] if not a.startswith("--")]
        mappings_path = _flag(args, "--mappings")
        mappings = None
        if mappings_path and os.path.exists(mappings_path):
            with open(mappings_path, encoding="utf-8") as fh:
                mappings = json.load(fh)
        result = classify_tags(files, mappings)
    else:
        sys.stderr.write("usage: solo-tags classify|skills|hooks [args] [--json]\n")
        sys.exit(2)

    sys.stdout.write(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
