"""Parity tests for solo-gate (Python port of gate-resolver.js + deps).

Builds a synthetic polyglot repo in a temp dir and asserts the Python resolver
produces the same gate plan as the Node original (when node is available), plus
targeted unit tests on classification and discovery.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
NODE_CLI = REPO / ".claude" / "workflows" / "lib" / "gate-resolver.js"
have_node = shutil.which("node") is not None and NODE_CLI.exists()


def _mk_polyglot_repo(root: Path) -> None:
    subprocess.run(["git", "init", "-q"], cwd=root, check=True)
    (root / "pyproject.toml").write_text(
        "[tool.uv.workspace]\nmembers = [\"packages/core\", \"packages/api\"]\n"
    )
    for pkg in ("packages/core", "packages/api"):
        (root / pkg).mkdir(parents=True)
        (root / pkg / "pyproject.toml").write_text("[project]\nname='x'\n")
    (root / "svc").mkdir()
    (root / "svc" / "go.mod").write_text("module svc\n\ngo 1.22\n")
    (root / "web").mkdir()
    (root / "web" / "package.json").write_text(
        json.dumps({"scripts": {"lint": "eslint", "test": "vitest"}})
    )
    (root / "pnpm-workspace.yaml").write_text("packages:\n  - 'web'\n")


def run_py(argv: list[str], cwd: Path, stdin: str | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-c", "from solo.gate import main; main()", *argv],
        cwd=cwd,
        input=stdin,
        capture_output=True,
        text=True,
        env={**os.environ, "PYTHONPATH": str(REPO)},
    )


def run_node(argv: list[str], cwd: Path, stdin: str | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["node", str(NODE_CLI), *argv], cwd=cwd, input=stdin, capture_output=True, text=True
    )


def test_discover_toolchains(tmp_path: Path) -> None:
    _mk_polyglot_repo(tmp_path)
    from solo.gate import discover

    cfg = discover(str(tmp_path))
    assert set(cfg["toolchains"]) == {"go", "py", "ts"}
    assert cfg["toolchains"]["py"]["dirs"] == ["packages/core", "packages/api"]
    assert cfg["toolchains"]["go"]["dirs"] == ["svc"]
    assert cfg["toolchains"]["ts"]["dirs"] == ["web"]
    # go declared before py (tie-break order)
    assert list(cfg["toolchains"]).index("go") < list(cfg["toolchains"]).index("py")


def test_classify_and_resolve(tmp_path: Path) -> None:
    _mk_polyglot_repo(tmp_path)
    from solo.gate import classify, discover, resolve

    cfg = discover(str(tmp_path))
    assert classify("packages/core/x.py", cfg)["toolchain"] == "py"
    assert classify("svc/main.go", cfg)["toolchain"] == "go"
    assert classify("web/app.ts", cfg)["toolchain"] == "ts"
    assert classify(".solo/spec/changes/c1/proposal.md", cfg)["toolchain"] == "meta"

    plan = resolve(["packages/core/x.py", "svc/main.go", "README.md"], cfg)
    assert set(plan["toolchains"]) == {"py", "go"}
    assert plan["flags"]["touchesSubmoduleOnly"] is False
    # always gate present
    assert any(g["name"] == "solo-spec-validate" for g in plan["always"])
    # ts package only has lint+test scripts -> no typecheck gate
    web_plan = resolve(["web/app.ts"], cfg)
    ts_unit = next(u for u in web_plan["units"] if u["toolchain"] == "ts")
    assert [g["name"] for g in ts_unit["gates"]] == ["lint", "test"]


def test_pipeline_config_from_solo_yaml(tmp_path: Path) -> None:
    """A `pipeline:` section in solo.yaml overrides zero-config discovery."""
    from solo.gate import get_config, load_config

    (tmp_path / "solo.yaml").write_text(
        "project:\n  name: demo\n"
        "pipeline:\n"
        "  templatesDir: custom/templates\n"
        "  toolchains:\n"
        "    py:\n"
        "      dirs: [src]\n"
        "      gates:\n"
        "        - {name: test, cmd: 'uv --directory {dir} run pytest'}\n"
        "  always:\n"
        "    - {name: validate, cmd: 'solo-spec validate'}\n"
    )
    cfg = load_config(str(tmp_path))
    assert cfg is not None
    assert cfg["toolchains"]["py"]["dirs"] == ["src"]

    # get_config prefers the pipeline section over discovery
    got = get_config(str(tmp_path))
    assert got["toolchains"]["py"]["gates"][0]["name"] == "test"

    # a solo.yaml with no pipeline section falls back to discovery (returns None here)
    (tmp_path / "solo.yaml").write_text("project:\n  name: demo\n")
    assert load_config(str(tmp_path)) is None


def test_templatesdir_from_solo_yaml(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from solo.templates import resolve_dir

    (tmp_path / "solo.yaml").write_text(
        "pipeline:\n  templatesDir: my/tpl/dir\n"
    )
    monkeypatch.chdir(tmp_path)
    assert resolve_dir(None).endswith("my/tpl/dir")
    assert resolve_dir("/explicit").endswith("/explicit")  # explicit wins


@pytest.mark.skipif(not have_node, reason="node or gate-resolver.js unavailable")
def test_parity_with_node(tmp_path: Path) -> None:
    _mk_polyglot_repo(tmp_path)
    files = "packages/core/x.py\nsvc/main.go\nweb/app.ts\ndocs/readme.md\n"
    py = run_py(["--stdin", "--json"], tmp_path, stdin=files)
    node = run_node(["--stdin", "--json"], tmp_path, stdin=files)
    assert py.returncode == 0 and node.returncode == 0, (py.stderr, node.stderr)

    def _normalize(plan: dict) -> dict:
        # The one intentional divergence: the always-gate command is unified to the
        # `solo-spec` console script instead of `node .../lib/solo-spec.js`.
        for g in plan.get("always", []):
            g["cmd"] = g["cmd"].replace(
                "node .claude/workflows/lib/solo-spec.js", "solo-spec"
            )
        return plan

    assert _normalize(json.loads(py.stdout)) == _normalize(json.loads(node.stdout))
