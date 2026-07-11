"""Parity tests for solo-spec (Python port of solo-spec.js).

Each test runs the Python CLI in a temp project and asserts on stdout/exit code.
Where Node is available, the test also runs the original solo-spec.js and asserts
byte-identical stdout, guarding the port against drift.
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
NODE_CLI = REPO / ".claude" / "workflows" / "lib" / "solo-spec.js"


def run_py(argv: list[str], cwd: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-c", "from solo.spec import main; main()", *argv],
        cwd=cwd,
        capture_output=True,
        text=True,
        env={**os.environ, "PYTHONPATH": str(REPO)},
    )


def run_node(argv: list[str], cwd: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["node", str(NODE_CLI), *argv], cwd=cwd, capture_output=True, text=True
    )


have_node = shutil.which("node") is not None and NODE_CLI.exists()


def test_init_and_list(tmp_path: Path) -> None:
    r = run_py(["init"], tmp_path)
    assert r.returncode == 0
    assert "initialized .solo/spec/" in r.stdout
    assert (tmp_path / ".solo" / "spec" / "changes" / "archive").is_dir()
    assert (tmp_path / ".solo" / "spec" / ".solo-spec.json").exists()

    # second init is idempotent
    r2 = run_py(["init"], tmp_path)
    assert "already initialized" in r2.stdout

    r3 = run_py(["list"], tmp_path)
    assert json.loads(r3.stdout) == {"active": [], "archived": []}


def test_new_validate_archive_cycle(tmp_path: Path) -> None:
    run_py(["init"], tmp_path)
    r = run_py(["new", "change", "c0001-demo"], tmp_path)
    assert r.returncode == 0
    assert r.stdout.strip() == "created change: c0001-demo"
    assert (tmp_path / ".solo" / "spec" / "changes" / "c0001-demo" / "proposal.md").exists()

    # list now shows it active
    assert json.loads(run_py(["list"], tmp_path).stdout)["active"] == ["c0001-demo"]

    # validate passes (proposal + tasks present, no strict deltas)
    v = run_py(["validate", "c0001-demo"], tmp_path)
    assert v.returncode == 0, v.stderr
    assert v.stdout.startswith("validate: ok")

    # archive moves it out of active
    a = run_py(["archive", "c0001-demo"], tmp_path)
    assert a.returncode == 0
    assert "archived: c0001-demo ->" in a.stdout
    listing = json.loads(run_py(["list"], tmp_path).stdout)
    assert listing["active"] == []
    assert len(listing["archived"]) == 1


def test_validate_missing_change(tmp_path: Path) -> None:
    run_py(["init"], tmp_path)
    r = run_py(["validate", "nope"], tmp_path)
    assert r.returncode == 1
    assert 'change "nope" not found' in r.stderr


def test_validate_strict_delta_prefix(tmp_path: Path) -> None:
    run_py(["init"], tmp_path)
    run_py(["new", "change", "c0002"], tmp_path)
    spec_dir = tmp_path / ".solo" / "spec" / "changes" / "c0002" / "specs" / "cap"
    spec_dir.mkdir(parents=True)
    # bad first line under --strict
    (spec_dir / "spec.md").write_text("# Not A Delta\n")
    r = run_py(["validate", "c0002", "--strict"], tmp_path)
    assert r.returncode == 1
    assert "first line must start with one of" in r.stderr
    # non-strict tolerates it
    assert run_py(["validate", "c0002"], tmp_path).returncode == 0
    # fix the delta prefix
    (spec_dir / "spec.md").write_text("# ADDED Requirement\n")
    assert run_py(["validate", "c0002", "--strict"], tmp_path).returncode == 0


def test_status_and_instructions(tmp_path: Path) -> None:
    run_py(["init"], tmp_path)
    run_py(["new", "change", "c0003"], tmp_path)
    s = json.loads(run_py(["status", "--change", "c0003", "--json"], tmp_path).stdout)
    assert s["name"] == "c0003"
    assert s["proposalPath"].endswith("c0003/proposal.md")
    assert s["specPaths"] == []

    missing = json.loads(run_py(["status", "--change", "ghost"], tmp_path).stdout)
    assert missing == {"error": "not found", "change": "ghost"}

    i = json.loads(
        run_py(["instructions", "proposal", "--change", "c0003", "--json"], tmp_path).stdout
    )
    assert i["path"].endswith("c0003/proposal.md")


@pytest.mark.skipif(not have_node, reason="node or solo-spec.js unavailable")
def test_parity_with_node(tmp_path: Path) -> None:
    """The Python port must match the Node original byte-for-byte on stdout."""
    for argv in (["init"], ["new", "change", "cX"], ["list"], ["validate", "cX"]):
        py = run_py(argv, tmp_path / "py")
        node = run_node(argv, tmp_path / "node")
        # normalize the absolute changeRoot paths that differ only by tmp dir
        assert py.returncode == node.returncode, argv
        assert py.stdout.replace(str(tmp_path / "py"), "") == node.stdout.replace(
            str(tmp_path / "node"), ""
        ), argv


@pytest.fixture(autouse=True)
def _mk_parity_dirs(tmp_path: Path) -> None:
    (tmp_path / "py").mkdir(exist_ok=True)
    (tmp_path / "node").mkdir(exist_ok=True)
