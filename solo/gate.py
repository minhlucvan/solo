"""solo-gate — map a change's touched files to the per-toolchain quality gates.

Python port of the former gate-resolver.js + its internal deps (discover.js,
load-config.js, run-hook.js). Resolves ``git diff --name-only`` output into the
exact, deduped set of gate commands the Verify step must run.

Resolution chain (no centralized config required):
  1. openspec/hooks/resolve-gates (executable) → its stdout JSON IS the plan.
  2. solo.config.json present                   → config-driven (back-compat).
  3. otherwise                                   → zero-config auto-discovery
     (synthesizes the inventory from the repo's own manifests).

Usage:
    git diff --name-only <base>...HEAD | solo-gate --stdin --json
    solo-gate packages/rag-core/x.py apps/portal/y.ts
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys

import yaml

# ─── Config file loader (pipeline section of solo.yaml) ─────────────────
#
# The gated-pipeline config (toolchains, gates, bench, always, taskSources,
# templatesDir, tags) lives under the `pipeline:` key of the project's
# solo.yaml — the single project config. When solo.yaml has no pipeline
# section, callers fall back to zero-config discovery.

CONFIG_NAME = "solo.yaml"


def find_config_path(start_dir: str | None = None) -> str | None:
    dir_ = os.path.abspath(start_dir or os.getcwd())
    while True:
        candidate = os.path.join(dir_, CONFIG_NAME)
        if os.path.exists(candidate):
            return candidate
        parent = os.path.dirname(dir_)
        if parent == dir_:
            return None
        dir_ = parent


def validate_config(config: object, source_path: str | None = None) -> dict:
    where = f" ({source_path})" if source_path else ""
    if not isinstance(config, dict):
        raise ValueError(f"solo.yaml pipeline{where} is not an object")
    toolchains = config.get("toolchains")
    if not isinstance(toolchains, dict):
        raise ValueError(f'solo.yaml pipeline{where} is missing a "toolchains" object')
    for name, tc in toolchains.items():
        if not isinstance(tc.get("dirs"), list):
            raise ValueError(f"solo.yaml pipeline{where}: toolchains.{name}.dirs must be a list")
        if not isinstance(tc.get("gates"), list):
            raise ValueError(f"solo.yaml pipeline{where}: toolchains.{name}.gates must be a list")
    if not isinstance(config.get("always"), list):
        raise ValueError(f'solo.yaml pipeline{where} is missing an "always" list')
    task_sources = config.get("taskSources")
    if task_sources is not None:
        if not isinstance(task_sources, list):
            raise ValueError(f'solo.yaml pipeline{where}: "taskSources" must be a list')
        for s in task_sources:
            if not isinstance(s, dict) or not s.get("name") or not s.get("type"):
                raise ValueError(
                    f"solo.yaml pipeline{where}: each taskSources entry needs "
                    "{ name, type, enabled?, config? }"
                )
    return config


def load_project_config(start_dir: str | None = None) -> dict | None:
    """Parse solo.yaml (walking up); return the whole document, or None."""
    p = find_config_path(start_dir)
    if not p:
        return None
    try:
        with open(p, encoding="utf-8") as fh:
            parsed = yaml.safe_load(fh.read())
    except (OSError, yaml.YAMLError):
        return None
    return parsed if isinstance(parsed, dict) else None


def load_config(start_dir: str | None = None) -> dict | None:
    """Return the validated `pipeline:` section of solo.yaml, or None if absent."""
    doc = load_project_config(start_dir)
    if not doc:
        return None
    pipeline = doc.get("pipeline")
    if not isinstance(pipeline, dict) or not pipeline.get("toolchains"):
        return None
    return validate_config(pipeline, find_config_path(start_dir))


# ─── Manifest discovery (was discover.js) ───────────────────────────────

PRUNE = {"node_modules", ".venv", ".git", "vendor", "dist", "build", ".next"}
PRUNE_FRAGMENTS = ["/.claude/worktrees/"]


def find_repo_root(start_dir: str | None = None) -> str:
    dir_ = os.path.abspath(start_dir or os.getcwd())
    while True:
        if os.path.exists(os.path.join(dir_, ".git")):
            return dir_
        parent = os.path.dirname(dir_)
        if parent == dir_:
            return os.path.abspath(start_dir or os.getcwd())
        dir_ = parent


def manifest_dirs(root: str, filename: str) -> list[str]:
    out: list[str] = []

    def walk(abs_: str) -> None:
        try:
            entries = list(os.scandir(abs_))
        except OSError:
            return
        if any(e.is_file() and e.name == filename for e in entries):
            rel = os.path.relpath(abs_, root)
            if rel and rel != ".":
                out.append(rel.replace(os.sep, "/"))
        for e in entries:
            if not e.is_dir():
                continue
            if e.name in PRUNE:
                continue
            child_rel = "/" + os.path.relpath(e.path, root).replace(os.sep, "/") + "/"
            if any(f in child_rel for f in PRUNE_FRAGMENTS):
                continue
            walk(e.path)

    walk(root)
    return sorted(out)


def read_file_safe(p: str) -> str | None:
    try:
        with open(p, encoding="utf-8") as fh:
            return fh.read()
    except OSError:
        return None


def py_gates(dir_: str) -> list[dict]:
    return [
        {"name": "lint", "cmd": f"uv --directory {dir_} run ruff check ."},
        {"name": "format", "cmd": f"uv --directory {dir_} run ruff format --check ."},
        {"name": "typecheck", "cmd": f"uv --directory {dir_} run pyright"},
        {"name": "test", "cmd": f"uv --directory {dir_} run python -m pytest -q"},
        {
            "name": "coverage",
            "cmd": f"uv --directory {dir_} run python -m pytest -q --cov --cov-report=term-missing",
        },
    ]


def go_gates(dir_: str) -> list[dict]:
    return [
        {"name": "build", "cmd": f"(cd {dir_} && go build ./...)"},
        {"name": "vet", "cmd": f"(cd {dir_} && go vet ./...)"},
        {"name": "test", "cmd": f"(cd {dir_} && go test -race ./...)"},
        {
            "name": "coverage",
            "cmd": f"(cd {dir_} && go test -race -coverprofile=cover.out ./... "
            "&& go tool cover -func=cover.out | tail -1)",
        },
    ]


def ts_gates(dir_: str, scripts: dict) -> list[dict]:
    want = ["typecheck", "lint", "test"]
    return [{"name": s, "cmd": f"(cd {dir_} && pnpm {s})"} for s in want if scripts.get(s)]


def parse_uv_members(text: str) -> list[str] | None:
    i = text.find("[tool.uv.workspace]")
    if i < 0:
        return None
    m = re.search(r"members\s*=\s*\[([\s\S]*?)\]", text[i:])
    if not m:
        return []
    body = "\n".join(re.sub(r"#.*$", "", line) for line in m.group(1).split("\n"))
    found = re.findall(r"[\"']([^\"']+)[\"']", body)
    return found


def discover_py(root: str) -> list[str]:
    pyproject = read_file_safe(os.path.join(root, "pyproject.toml"))
    dirs = parse_uv_members(pyproject) if pyproject else None
    if dirs is None:
        dirs = [d for d in manifest_dirs(root, "pyproject.toml") if d != ""]
    return [d for d in dirs if d]


def discover_go(root: str) -> list[str]:
    return manifest_dirs(root, "go.mod")


def parse_pnpm_packages(text: str) -> list[str]:
    out: list[str] = []
    in_pkgs = False
    for line in text.split("\n"):
        if re.match(r"^packages:\s*$", line):
            in_pkgs = True
            continue
        if not in_pkgs:
            continue
        m = re.match(r"^\s*-\s*['\"]?([^'\"#\s]+)['\"]?", line)
        if m:
            out.append(m.group(1))
            continue
        if re.match(r"^\S", line):
            break
    return out


def expand_glob(root: str, pattern: str) -> list[str]:
    if pattern.endswith("/*"):
        base = pattern[:-2]
        abs_base = os.path.join(root, base)
        try:
            entries = list(os.scandir(abs_base))
        except OSError:
            return []
        return [
            f"{base}/{e.name}"
            for e in entries
            if e.is_dir() and e.name not in PRUNE
        ]
    return [pattern]


def discover_ts(root: str) -> list[dict]:
    ws = read_file_safe(os.path.join(root, "pnpm-workspace.yaml"))
    if ws:
        candidates = [
            d for p in parse_pnpm_packages(ws) for d in expand_glob(root, p)
        ]
    else:
        candidates = [d for d in manifest_dirs(root, "package.json") if d != ""]
    units: list[dict] = []
    for d in candidates:
        pkg = read_file_safe(os.path.join(root, d, "package.json"))
        if not pkg:
            continue
        try:
            scripts = json.loads(pkg).get("scripts", {}) or {}
        except json.JSONDecodeError:
            continue
        if not scripts.get("lint"):
            continue
        units.append({"dir": d, "scripts": scripts})
    return units


def infer_github_repo(root: str) -> str | None:
    try:
        url = subprocess.run(
            ["git", "-C", root, "remote", "get-url", "origin"],
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()
    except (subprocess.CalledProcessError, FileNotFoundError):
        return None
    m = re.search(r"github\.com[:/]([^/]+/[^/]+?)(?:\.git)?$", url)
    return m.group(1) if m else None


def discover_task_sources(start_dir: str | None = None) -> list[dict]:
    repo = infer_github_repo(find_repo_root(start_dir))
    if not repo:
        return []
    return [
        {
            "name": "github",
            "type": "gh-issues",
            "enabled": True,
            "config": {"repo": repo, "label": ""},
        }
    ]


def discover(start_dir: str | None = None) -> dict:
    root = find_repo_root(start_dir)
    toolchains: dict = {}

    # Declare `go` before `py` so Go wins an equal-length prefix tie.
    go = discover_go(root)
    if go:
        toolchains["go"] = {"dirs": go, "gates": []}
    py = discover_py(root)
    if py:
        toolchains["py"] = {"dirs": py, "gates": []}
    ts = discover_ts(root)
    if ts:
        toolchains["ts"] = {"dirs": [u["dir"] for u in ts], "gates": []}

    if "go" in toolchains:
        toolchains["go"]["gates"] = go_gates("{dir}")
    if "py" in toolchains:
        toolchains["py"]["gates"] = py_gates("{dir}")
    if "ts" in toolchains:
        toolchains["ts"]["gates"] = ts_gates("{dir}", {"typecheck": 1, "lint": 1, "test": 1})
        toolchains["ts"]["gatesByDir"] = {u["dir"]: ts_gates("{dir}", u["scripts"]) for u in ts}

    bench: dict = {
        "prefix": "benchmarks/",
        "dir": "benchmarks",
        "alsoWhenToolchains": ["py"],
        "gates": [],
    }
    if os.path.exists(os.path.join(root, "benchmarks", "ci-free-gates.sh")):
        bench["gates"] = [{"name": "free-ladder", "cmd": "bash benchmarks/ci-free-gates.sh"}]

    migration: dict = {"pattern": "(^|/)(migrations|alembic)/"}
    alembic_dirs = manifest_dirs(root, "alembic.ini")
    if alembic_dirs:
        d = alembic_dirs[0]
        migration["gate"] = {
            "name": "migration",
            "cmd": f"uv --directory {d} run alembic upgrade head  # needs DATABASE_URL",
        }

    return {
        "toolchains": toolchains,
        "bench": bench,
        "metaPrefixes": ["openspec/", "docs/", ".claude/", ".github/"],
        "always": [
            {"name": "solo-spec-validate", "cmd": 'solo-spec validate "<change>" --strict'}
        ],
        "migration": migration,
        "customGates": [],
        "taskSources": discover_task_sources(root),
        "_discovered": True,
    }


# ─── Executable hook contract (was run-hook.js) ─────────────────────────


def hook_path(name: str, start_dir: str | None = None) -> str:
    return os.path.join(find_repo_root(start_dir), "openspec", "hooks", name)


def is_executable(p: str) -> bool:
    return os.path.isfile(p) and os.access(p, os.X_OK)


def run_hook(name: str, stdin_str: str | None, start_dir: str | None = None) -> dict | None:
    p = hook_path(name, start_dir)
    if not is_executable(p):
        return None
    out = subprocess.run(
        [p], input="" if stdin_str is None else str(stdin_str), capture_output=True, text=True
    )
    if out.returncode != 0:
        raise RuntimeError(f"hook {name} exited {out.returncode}: {out.stderr}")
    trimmed = (out.stdout or "").strip()
    return json.loads(trimmed) if trimmed else {}


# ─── Resolution (was gate-resolver.js) ──────────────────────────────────


def get_config(start_dir: str | None = None) -> dict:
    cfg = load_config(start_dir)
    return cfg if cfg else discover(start_dir)


def longest_prefix_match(file: str, dirs: list[str]) -> str | None:
    best: str | None = None
    for d in dirs:
        if (file == d or file.startswith(d + "/")) and (best is None or len(d) > len(best)):
            best = d
    return best


def subst(cmd: str, variables: dict) -> str:
    return re.sub(r"\{(\w+)\}", lambda m: variables.get(m.group(1), m.group(0)), cmd)


def bench_cfg(config: dict) -> dict:
    return config.get("bench") or {
        "prefix": "benchmarks/",
        "dir": "benchmarks",
        "gates": [],
        "alsoWhenToolchains": [],
    }


def classify(file: str, config: dict | None = None) -> dict:
    if config is None:
        config = get_config()
    candidates = []
    for order, (name, tc) in enumerate(config["toolchains"].items()):
        hit = longest_prefix_match(file, tc.get("dirs") or [])
        if hit:
            candidates.append({"toolchain": name, "unitDir": hit, "order": order})
    if candidates:
        candidates.sort(key=lambda c: (-len(c["unitDir"]), c["order"]))
        return {"toolchain": candidates[0]["toolchain"], "unitDir": candidates[0]["unitDir"]}
    bench = bench_cfg(config)
    if bench.get("prefix") and file.startswith(bench["prefix"]):
        return {"toolchain": "bench", "unitDir": bench.get("dir") or "benchmarks"}
    for p in config.get("metaPrefixes") or []:
        if file.startswith(p):
            return {"toolchain": "meta"}
    if "/" not in file and file.endswith(".md"):
        return {"toolchain": "meta"}
    return {"toolchain": "meta"}


def gates_for(c: dict, config: dict) -> list[dict]:
    if c["toolchain"] == "bench":
        return [
            {"name": g["name"], "cmd": subst(g["cmd"], {"dir": c["unitDir"]})}
            for g in (bench_cfg(config).get("gates") or [])
        ]
    tc = config["toolchains"].get(c["toolchain"])
    if not tc:
        return []
    by_dir = tc.get("gatesByDir") or {}
    list_ = by_dir.get(c["unitDir"]) or tc.get("gates") or []
    return [{"name": g["name"], "cmd": subst(g["cmd"], {"dir": c["unitDir"]})} for g in list_]


def resolve(files: list[str], config: dict | None = None) -> dict:
    if config is None:
        config = get_config()
    bench = bench_cfg(config)
    migration = config.get("migration") or {}
    migration_re = re.compile(migration["pattern"]) if migration.get("pattern") else None

    flags = {"touchesMigrations": False, "touchesBench": False, "touchesSubmoduleOnly": True}
    seen: dict[str, dict] = {}
    for raw in files:
        file = str(raw).strip()
        if not file:
            continue
        if migration_re and migration_re.search(file):
            flags["touchesMigrations"] = True
        if bench.get("prefix") and file.startswith(bench["prefix"]):
            flags["touchesBench"] = True
        c = classify(file, config)
        if c["toolchain"] != "meta":
            flags["touchesSubmoduleOnly"] = False
        if c["toolchain"] == "meta":
            continue
        key = f"{c['toolchain']}:{c.get('unitDir') or ''}"
        if key not in seen:
            seen[key] = c

    units = [
        {"toolchain": c["toolchain"], "unitDir": c["unitDir"], "gates": gates_for(c, config)}
        for c in seen.values()
    ]
    toolchains: list[str] = list(dict.fromkeys(u["toolchain"] for u in units))

    trigger = bench.get("alsoWhenToolchains") or []
    if (
        bench.get("gates")
        and (any(t in toolchains for t in trigger) or flags["touchesBench"])
        and not any(u["toolchain"] == "bench" for u in units)
    ):
        bdir = bench.get("dir") or "benchmarks"
        units.append(
            {
                "toolchain": "bench",
                "unitDir": bdir,
                "gates": gates_for({"toolchain": "bench", "unitDir": bdir}, config),
            }
        )
        if "bench" not in toolchains:
            toolchains.append("bench")

    always = [{"name": g["name"], "cmd": g["cmd"]} for g in (config.get("always") or [])]
    if flags["touchesMigrations"] and migration.get("gate"):
        always.append({"name": migration["gate"]["name"], "cmd": migration["gate"]["cmd"]})

    custom = []
    for g in config.get("customGates") or []:
        w = g.get("when") or {}
        match = True
        if w.get("touchesMigrations") and not flags["touchesMigrations"]:
            match = False
        if w.get("touchesBench") and not flags["touchesBench"]:
            match = False
        if w.get("touches") and not any(str(f).startswith(w["touches"]) for f in files):
            match = False
        if isinstance(w.get("toolchains"), list) and not any(
            t in toolchains for t in w["toolchains"]
        ):
            match = False
        if match:
            custom.append({"name": g["name"], "cmd": g["cmd"]})

    return {
        "toolchains": toolchains,
        "units": units,
        "flags": flags,
        "always": always,
        "custom": custom,
        "source": "discover" if config.get("_discovered") else "config",
    }


def resolve_plan(files: list[str], start_dir: str | None = None) -> dict:
    hooked = run_hook("resolve-gates", "\n".join(files) + "\n", start_dir)
    if hooked:
        hooked["source"] = "hook"
        return hooked
    return resolve(files, get_config(start_dir))


# ─── CLI ────────────────────────────────────────────────────────────────


def render(plan: dict) -> str:
    lines = []
    lines.append(
        f"# Gate plan — toolchains: {', '.join(plan['toolchains']) or '(none / meta-only)'}"
    )
    lines.append(f"# flags: {json.dumps(plan['flags'], separators=(',', ':'))}")
    for u in plan["units"]:
        lines.append(f"\n## {u['toolchain']}  {u['unitDir']}")
        for g in u["gates"]:
            lines.append(g["cmd"])
    if plan.get("custom"):
        lines.append("\n## custom")
        for g in plan["custom"]:
            lines.append(g["cmd"])
    lines.append("\n## always")
    for g in plan["always"]:
        lines.append(g["cmd"])
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> None:
    args = list(sys.argv[1:] if argv is None else argv)
    want_json = "--json" in args
    use_stdin = "--stdin" in args
    file_args = [a for a in args if not a.startswith("--")]

    files = (
        [line for line in sys.stdin.read().split("\n") if line] if use_stdin else file_args
    )
    plan = resolve_plan(files)
    if want_json:
        sys.stdout.write(json.dumps(plan, indent=2) + "\n")
    else:
        sys.stdout.write(render(plan) + "\n")


if __name__ == "__main__":
    main()
