"""Unit tests for core::store — run with `uv run pytest` from modules/core/."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import store  # noqa: E402


def setup_function() -> None:
    store.reset()


def test_save_returns_record_with_id() -> None:
    rec = store.save("https://example.com", "Example")
    assert rec.id
    assert rec.url == "https://example.com"
    assert rec.title == "Example"


def test_search_matches_title_and_url_case_insensitive() -> None:
    store.save("https://python.org", "Python Home")
    store.save("https://rust-lang.org", "Rust")
    assert len(store.search("python")) == 1
    assert len(store.search("ORG")) == 2
    assert store.search("nope") == []


def test_get_roundtrips() -> None:
    rec = store.save("https://a.dev", "A")
    assert store.get(rec.id).title == "A"


def test_ping() -> None:
    assert store.ping() is True
