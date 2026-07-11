# CLAUDE.md — Solo framework repo (not a solo project)

This repo has **two development surfaces**. Know which one you're on:

| Surface | Is | Lives in | Tooling & manual |
|---|---|---|---|
| **Solo** (the framework) | the tooling that *builds* products | this repo's root: `solo/`, `tests/`, `docs/` | developed with `pytest`; guided by **this file** |
| **Workspace** (an instance project) | a *product* built with the tooling | `workspace/` (the template) → scaffolded projects | the full `.claude/` tooling + its own `CLAUDE.md` — **both live under `workspace/`** |

**The `.claude/` commands, agents, skills, workflows, and hooks belong to the
workspace surface — they live in `workspace/.claude/`, not at the repo root.** The
Solo framework surface is a Python package; it has no `.claude/` of its own.

- **Building a product?** Wrong surface. → `workspace/CLAUDE.md` + `docs/runbook.md`.
- **Improving the framework?** Here. Guidance below.

See **`docs/development-angles.md`** for the split.

---

## Working on the Solo framework

What lives here:

```
solo/        # Python package — the solo-* CLI tools (state, scout, spec, gate, ...)
tests/       # pytest suite
workspace/   # the instance-project TEMPLATE — its own CLAUDE.md + the full .claude/ tooling
docs/        # runbook, development-angles, docs-structure
```

Rules:

- **Don't build product features here** — build the *mechanism* that lets a
  workspace build them. A product feature belongs in a workspace.
- **The pipeline tooling is workspace-owned.** To change a `/solo:*` command, a
  skill, an agent, or a workflow, edit it under **`workspace/.claude/`** — that is
  its home now, not the root.
- **TDD is the law.** Every change to `solo/` goes Red → Green → Refactor with a
  `pytest` in `tests/`. Gates: `uv run pytest`, `uv run ruff check solo/`,
  `uv run mypy solo/` — all green. For prompt/skill/agent/workflow Markdown, the
  "test" is a dry read-through against a real scenario (confirm every path/command
  exists).
- **Public API.** The `solo-*` CLI JSON, the `.solo/state.json` schema, the
  interface-spec format, the `/solo:*` command names, and the `workspace/` template
  are consumed downstream — change deliberately; keep stable or migrate call sites.
- **Decision Ladder & safety** apply as everywhere: YAGNI → reuse → stdlib →
  platform → deps → one-liner → MVP; never cut input validation, state integrity,
  or secrets handling. Small because necessary, not golfed.

Before done: failing-first test now green (`pytest`+`ruff`+`mypy`); docs
(`README.md`, `docs/runbook.md`, workspace skill/command prose) match. Report
honestly — paste failing output; state verified-and-working plainly.
