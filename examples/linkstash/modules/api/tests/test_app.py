"""Unit tests for api::cli — run with `uv run pytest` from modules/api/."""

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import app  # noqa: E402


def setup_function() -> None:
    os.environ["LINKSTASH_DB"] = ""  # force in-memory
    app.store.reset()


def test_add_confirms() -> None:
    line = app.add("https://example.com", "Example")
    assert "saved" in line
    assert "Example" in line


def test_find_returns_matches() -> None:
    app.add("https://python.org", "Python")
    app.add("https://go.dev", "Go")
    assert len(app.find("python")) == 1
    assert app.find("nothing") == []


def test_main_ping(capsys) -> None:
    app.main(["ping"])
    assert capsys.readouterr().out.strip() == "ok"
