"""solo-template — discover + manage optional, skill-like task-planning templates.

Python port of templates.js. A *template* is a folder under ``templatesDir``
(default ``.solo/spec/templates/``) holding a ``TEMPLATE.md`` with ``name`` +
``description`` frontmatter and a planning-guide body. Templates are optional:
during planning the agent lists them and uses one only if it matches the change.

Usage:
    solo-template list [--json] [--dir <d>]
    solo-template show <name> [--json] [--dir <d>]
    solo-template path <name> [--dir <d>]
    printf '%s' "<body>" | solo-template create <name> --description "<d>" [--force]
    solo-template remove <name> [--dir <d>]
"""

from __future__ import annotations

import json
import os
import re
import shutil
import sys

import yaml

TEMPLATE_FILE = "TEMPLATE.md"
DEFAULT_DIR = ".solo/spec/templates"


def resolve_dir(explicit_dir: str | None) -> str:
    """explicit --dir > solo.yaml pipeline.templatesDir > default."""
    if explicit_dir:
        return os.path.abspath(explicit_dir)
    configured = DEFAULT_DIR
    try:
        dir_ = os.getcwd()
        while True:
            c = os.path.join(dir_, "solo.yaml")
            if os.path.exists(c):
                with open(c, encoding="utf-8") as fh:
                    doc = yaml.safe_load(fh.read())
                pipeline = doc.get("pipeline") if isinstance(doc, dict) else None
                if isinstance(pipeline, dict) and isinstance(pipeline.get("templatesDir"), str):
                    configured = pipeline["templatesDir"]
                break
            parent = os.path.dirname(dir_)
            if parent == dir_:
                break
            dir_ = parent
    except (OSError, yaml.YAMLError):
        pass
    return os.path.abspath(configured)


def parse_frontmatter(text: str) -> tuple[dict, str]:
    """Read the leading --- ... --- block as key: value lines; return (fm, body)."""
    fm: dict = {}
    m = re.match(r"^---\r?\n([\s\S]*?)\r?\n---\r?\n?([\s\S]*)$", text)
    if not m:
        return fm, text
    for line in re.split(r"\r?\n", m.group(1)):
        i = line.find(":")
        if i == -1:
            continue
        k = line[:i].strip()
        v = line[i + 1 :].strip()
        if (v.startswith('"') and v.endswith('"')) or (v.startswith("'") and v.endswith("'")):
            v = v[1:-1]
        if k:
            fm[k] = v
    return fm, m.group(2)


def file_for(dir_: str, name: str) -> str:
    return os.path.join(dir_, name, TEMPLATE_FILE)


def get(dir_: str, name: str) -> dict | None:
    file = file_for(dir_, name)
    if not os.path.exists(file):
        return None
    with open(file, encoding="utf-8") as fh:
        text = fh.read()
    fm, body = parse_frontmatter(text)
    return {
        "name": fm.get("name") or name,
        "description": fm.get("description") or "",
        "file": file,
        "body": body,
    }


def list_templates(dir_: str) -> list[dict]:
    if not os.path.exists(dir_):
        return []
    out = []
    for entry in os.scandir(dir_):
        if not entry.is_dir():
            continue
        t = get(dir_, entry.name)
        if t:
            out.append({"name": t["name"], "description": t["description"], "file": t["file"]})
    return sorted(out, key=lambda t: t["name"])


def create(dir_: str, name: str, description: str | None, body: str | None, force: bool) -> dict:
    if not re.match(r"^[a-z0-9][a-z0-9-]*$", name):
        raise ValueError(f'template name must be kebab-case ([a-z0-9-]): "{name}"')
    file = file_for(dir_, name)
    if os.path.exists(file) and not force:
        raise ValueError(
            f'template "{name}" already exists at {file} (use --force / template-update)'
        )
    if body and body.strip():
        body_out = re.sub(r"\s*$", "", body) + "\n"
    else:
        body_out = f"# {name}\n\n<planning guide for this kind of work>\n"
    content = f"---\nname: {name}\ndescription: {description or ''}\n---\n" + body_out
    os.makedirs(os.path.dirname(file), exist_ok=True)
    with open(file, "w", encoding="utf-8") as fh:
        fh.write(content)
    return {"name": name, "description": description or "", "file": file}


def remove(dir_: str, name: str) -> dict:
    folder = os.path.join(dir_, name)
    file = file_for(dir_, name)
    if not os.path.exists(file):
        raise ValueError(f'template "{name}" not found at {file}')
    shutil.rmtree(folder, ignore_errors=True)
    return {"name": name, "removed": folder}


# ─── CLI ────────────────────────────────────────────────────────────────


def _flag(args: list[str], name: str) -> str | None:
    i = args.index(name) if name in args else -1
    return args[i + 1] if i != -1 and i + 1 < len(args) else None


def _read_stdin() -> str:
    try:
        return sys.stdin.read()
    except OSError:
        return ""


def main(argv: list[str] | None = None) -> None:
    args = list(sys.argv[1:] if argv is None else argv)
    cmd = args[0] if args else None
    want_json = "--json" in args
    dir_ = resolve_dir(_flag(args, "--dir"))
    positional = [a for a in args[1:] if not a.startswith("--")]

    def out(obj: object, line: str) -> None:
        sys.stdout.write((json.dumps(obj, indent=2) if want_json else line) + "\n")

    try:
        if cmd == "list":
            items = list_templates(dir_)
            out(items, "\n".join(f"{t['name']}\t{t['description']}" for t in items))
        elif cmd == "show":
            t = get(dir_, positional[0])
            if not t:
                raise ValueError(f'template "{positional[0]}" not found')
            out(t, f"# {t['name']}\n{t['description']}\n\n{t['body']}")
        elif cmd == "path":
            t = get(dir_, positional[0])
            if not t:
                raise ValueError(f'template "{positional[0]}" not found')
            sys.stdout.write(t["file"] + "\n")
        elif cmd == "create":
            body = _read_stdin() if ("--body-stdin" in args or not sys.stdin.isatty()) else ""
            t = create(
                dir_, positional[0], _flag(args, "--description"), body, "--force" in args
            )
            out(t, f"created {t['file']}")
        elif cmd == "remove":
            r = remove(dir_, positional[0])
            out(r, f"removed {r['removed']}")
        else:
            sys.stderr.write(
                "usage: solo-template list|show|path|create|remove [name] "
                "[--description d] [--dir d] [--json]\n"
            )
            sys.exit(2)
    except ValueError as e:
        sys.stderr.write(f"templates: {e}\n")
        sys.exit(1)


if __name__ == "__main__":
    main()
