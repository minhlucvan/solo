"""Tests for solo-template and solo-tags (ports of templates.js / tag-resolver.js)."""

from __future__ import annotations

from pathlib import Path

from solo import tags as tagmod
from solo import templates as tpl


def test_create_list_show_remove(tmp_path: Path) -> None:
    d = str(tmp_path / "templates")
    made = tpl.create(d, "my-flow", "when building flows", "# My Flow\n\nSteps here.", False)
    assert made["file"].endswith("my-flow/TEMPLATE.md")
    assert Path(made["file"]).exists()

    items = tpl.list_templates(d)
    assert [t["name"] for t in items] == ["my-flow"]
    assert items[0]["description"] == "when building flows"

    got = tpl.get(d, "my-flow")
    assert got is not None
    assert got["name"] == "my-flow"
    assert "Steps here." in got["body"]

    r = tpl.remove(d, "my-flow")
    assert r["removed"].endswith("my-flow")
    assert tpl.list_templates(d) == []


def test_create_rejects_bad_name_and_duplicate(tmp_path: Path) -> None:
    d = str(tmp_path / "t")
    import pytest

    with pytest.raises(ValueError, match="kebab-case"):
        tpl.create(d, "Bad_Name", "x", "", False)
    tpl.create(d, "ok", "x", "", False)
    with pytest.raises(ValueError, match="already exists"):
        tpl.create(d, "ok", "x", "", False)
    # --force overwrites
    tpl.create(d, "ok", "y", "", True)
    assert tpl.get(d, "ok")["description"] == "y"


def test_parse_frontmatter_roundtrip(tmp_path: Path) -> None:
    fm, body = tpl.parse_frontmatter('---\nname: a\ndescription: "hi there"\n---\nBODY\n')
    assert fm == {"name": "a", "description": "hi there"}
    assert body.strip() == "BODY"


def test_tags_match_and_classify() -> None:
    assert tagmod.tags_match(["ui", "api"], []) is True  # universal
    assert tagmod.tags_match(["ui"], ["ui"]) is True
    assert tagmod.tags_match(["ui"], ["ui", "api"]) is False  # AND logic
    assert tagmod.tags_match([], ["ui"]) is False

    mappings = {"ui": {"paths": ["web/"]}, "api": {"paths": ["svc/api/"]}}
    assert set(tagmod.classify_tags(["web/app.tsx", "svc/api/h.go"], mappings)) == {"ui", "api"}
    assert tagmod.classify_tags(["README.md"], mappings) == []


def test_resolve_skills_by_tags(tmp_path: Path) -> None:
    root = tmp_path / "skills"
    (root / "sec").mkdir(parents=True)
    (root / "sec" / "SKILL.md").write_text("---\nname: sec\ntags: [security]\n---\nbody\n")
    (root / "uni").mkdir()
    (root / "uni" / "SKILL.md").write_text("---\nname: uni\n---\nuniversal\n")

    # universal skill always matches; tagged one only with the tag
    names = {s["name"] for s in tagmod.resolve_skills([], [str(root)])}
    assert names == {"uni"}
    names = {s["name"] for s in tagmod.resolve_skills(["security"], [str(root)])}
    assert names == {"uni", "sec"}
