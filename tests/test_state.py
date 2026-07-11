"""Tests for the solo package tools."""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

from solo.state import SoloState, ValidationError


def test_state_empty():
    """A fresh state should have default values."""
    state = SoloState()
    assert state.phase == "init"
    assert state.timeline == []


def test_state_phase_transition():
    """Set phase → enter → complete transitions should work."""
    state = SoloState()
    state.set_phase("init", "done")
    assert state.timeline[0].status == "done"
    assert state.timeline[0].completed_at is not None


def test_state_enter_phase():
    """enter_phase should set phase and mark in_progress."""
    state = SoloState()
    state.enter_phase("research")
    assert state.phase == "research"
    assert state.timeline[0].status == "in_progress"
    assert state.timeline[0].started_at is not None


def test_state_invalid_transition():
    """Transition from done to in_progress should be rejected."""
    import pytest
    state = SoloState()
    state.set_phase("init", "done")
    with pytest.raises(ValidationError):
        state.set_phase("init", "in_progress")


def test_state_serialize_roundtrip(tmp_path: Path):
    """Writing and re-reading a state file should preserve data."""
    path = tmp_path / "state.json"
    state = SoloState(project="test")
    state.enter_phase("init")
    state.complete_phase("init", "done")
    state.write(path)

    loaded = SoloState.from_file(path)
    assert loaded.project == "test"
    assert len(loaded.timeline) == 1
    assert loaded.timeline[0].name == "init"
    assert loaded.timeline[0].status == "done"


def test_state_gate_approve():
    """Gate approvals should be recorded."""
    state = SoloState()
    state.gate_approve("brief")
    assert state.gates["brief"] == "approved"


def test_state_next_phase():
    """next_phase should return the first unstarted phase."""
    state = SoloState()
    assert state.next_phase == "init"
    state.complete_phase("init", "done")
    assert state.next_phase == "research"


def test_state_is_complete():
    """is_complete should be true when all timeline entries are done/skipped."""
    state = SoloState()
    assert state.is_complete is True  # empty timeline = complete
    state.set_phase("init", "done")
    assert state.is_complete is True
    state.set_phase("research", "in_progress")
    assert state.is_complete is False


def test_state_module_upsert():
    """Module state should be creatable and updatable."""
    state = SoloState()
    state.upsert_module("core", status="in_progress")
    assert state.modules["core"].status == "in_progress"
    state.upsert_module("core", shipped_changes=3)
    assert state.modules["core"].shipped_changes == 3
