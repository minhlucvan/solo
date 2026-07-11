"""Tests for the solo stub generator."""

from __future__ import annotations

from pathlib import Path

from solo.stubgen import parse_interface, generate_stub


SAMPLE_SPEC = """# Interface: core::search

## Provided by: core
## Consumed by: api
## Contract version: 1

## Data Types
### Record
- `id: str` — unique identifier
- `content: str` — document body

### SearchQuery
- `text: str` — search text
- `top_k: int` — max results

## Functions
### `search(query: SearchQuery) -> list[Record]`
- Execute a search

### `ping() -> bool`
- Health check

## Stub Specification
- `search()` returns [] by default
- `ping()` returns True
"""


def test_parse_interface(tmp_path: Path):
    spec_path = tmp_path / "spec.md"
    spec_path.write_text(SAMPLE_SPEC)
    spec = parse_interface(spec_path)
    assert spec.name == "core::search"
    assert spec.version == 1
    assert spec.provider == "core"
    assert spec.consumer == "api"
    assert len(spec.functions) == 2
    assert spec.functions[0].name == "search"
    assert spec.functions[1].name == "ping"


def test_generate_stub(tmp_path: Path):
    spec_path = tmp_path / "spec.md"
    spec_path.write_text(SAMPLE_SPEC)
    spec = parse_interface(spec_path)
    code = generate_stub(spec)
    assert "class SearchStub" in code
    assert "def search" in code
    assert "def ping" in code


def test_stub_is_valid_python(tmp_path: Path):
    spec_path = tmp_path / "spec.md"
    spec_path.write_text(SAMPLE_SPEC)
    spec = parse_interface(spec_path)
    code = generate_stub(spec)
    compile(code, "<string>", "exec")  # should not raise SyntaxError
