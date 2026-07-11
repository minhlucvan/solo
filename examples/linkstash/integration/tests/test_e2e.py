"""End-to-end test: the api CLI wired to the real core store.

Run with `uv run pytest` from the integration/ directory. Proves the
contract holds when the stub is replaced by the real provider.
"""

import os
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(_ROOT / "modules" / "api" / "src"))
sys.path.insert(0, str(_ROOT / "modules" / "core" / "src"))

import app  # noqa: E402


def setup_function() -> None:
    os.environ["LINKSTASH_DB"] = ""  # force in-memory for a hermetic test
    app.store.reset()


def test_add_then_find_roundtrip(capsys) -> None:
    app.main(["add", "https://claude.ai", "Claude"])
    capsys.readouterr()  # drain
    app.main(["find", "claude"])
    out = capsys.readouterr().out
    assert "Claude" in out
    assert "https://claude.ai" in out


def test_find_miss_reports_no_matches(capsys) -> None:
    app.main(["find", "absent"])
    assert "(no matches)" in capsys.readouterr().out
