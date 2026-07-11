"""Tests for the solo discover and deps modules."""

from __future__ import annotations

from pathlib import Path

from solo.discover import discover, _topological_sort


def test_topological_sort_empty():
    assert _topological_sort([]) == []


def test_topological_sort_single():
    modules = [{"name": "a", "depends_on": []}]
    result = _topological_sort(modules)
    assert [m["name"] for m in result] == ["a"]


def test_topological_sort_ordered():
    modules = [
        {"name": "b", "depends_on": ["a"]},
        {"name": "a", "depends_on": []},
    ]
    result = _topological_sort(modules)
    names = [m["name"] for m in result]
    assert names.index("a") < names.index("b")


def test_topological_sort_cycle_detected():
    modules = [
        {"name": "a", "depends_on": ["b"]},
        {"name": "b", "depends_on": ["a"]},
    ]
    import pytest
    with pytest.raises(ValueError, match="Circular dependency"):
        _topological_sort(modules)


def test_discover_no_modules_dir(tmp_path: Path):
    """discover() should return [] when no modules/ dir exists."""
    assert discover(tmp_path) == []
