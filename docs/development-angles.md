# Two Development Angles: Framework vs Workspace

Solo cleanly separates two **development surfaces**. They use different
directories, different `CLAUDE.md` manuals, and different mindsets. Knowing which
one you're on prevents the most common confusion — editing the tool when you meant
to build the product, or vice versa.

The key separation of concerns: **the `.claude/` tooling (commands, agents,
skills, workflows, hooks) belongs to the workspace surface.** It lives in
`workspace/.claude/` — the framework surface (the root) has no `.claude/` of its own.

```
┌──────────────────────────────┐      scaffold from      ┌──────────────────────────────┐
│  SURFACE 1 — SOLO FRAMEWORK   │  ───────────────────▶   │  SURFACE 2 — WORKSPACE       │
│  (builds the tooling)        │   copy workspace/ +      │  (an instance product)       │
│                              │   fill + init            │                              │
│  solo/     Python CLIs       │                          │  CLAUDE.md   product manual  │
│  tests/    pytest suite      │                          │  .claude/    the tooling ◀── │  ← lives here
│  docs/     framework docs    │                          │  docs/       product/research│
│  workspace/  the template ───┼── contains Surface 2 ───▶│  modules/    the code        │
│              (incl. .claude) │                          │  solo.yaml   config          │
└──────────────────────────────┘                          └──────────────────────────────┘
     no .claude/ at root                                    runs the /solo:* pipeline
```

## Surface 1 — The Solo framework

**Where:** this repository's root. **Manual:** the root `CLAUDE.md`.

You improve the *mechanism*: the `solo-*` Python CLIs (`solo/` + `tests/`), the
framework docs, and the `workspace/` template — which itself contains Surface 2
(its `CLAUDE.md` and the full `.claude/` tooling).

- Work is TDD against `pytest`; gates are `pytest` + `ruff` + `mypy`.
- The root has **no `.claude/`** — the `/solo:*` commands, skills, agents, and
  workflows are workspace concerns and live in `workspace/.claude/`. Edit them there.
- `workspace/` (template shape), the state schema, CLI JSON, and command names are
  **public API** — a change ships to every new project. Keep them stable or migrate.
- If your change is really about building a product feature, it belongs in a
  workspace, not here.

## Surface 2 — A workspace (product)

**Where:** a project scaffolded from the `workspace/` template. **Manual:** that
project's root `CLAUDE.md` (from `workspace/CLAUDE.md`).

You are building the *product*: running discovery → plan → develop → integrate →
review → ship on your app, using the `.claude/` tooling that ships with the project.

- Work follows the pipeline in [`runbook.md`](runbook.md).
- Docs live in the standard tree ([`docs/README.md`](README.md)).
- Product code lives in `modules/`, developed test-first behind interface contracts.
- The tooling under `.claude/` is workspace-owned. When *building a product* you
  use it; when *improving the tooling itself* you're maintaining the `workspace/`
  template (Surface 1's job), which is where the tooling actually lives.

## The bridge: scaffolding

Starting a product = create Surface 2 from the `workspace/` template (backed by the
`workspace-install` skill):

1. Copy the whole `workspace/` template → the new project — its `CLAUDE.md`,
   `docs/`, `solo.yaml`, `modules/`, **and the `.claude/` tooling** (commands,
   skills, agents, workflows, hooks). One copy; the tooling is already inside.
2. Fill `{{PROJECT_NAME}}` / `{{PROJECT_GOAL}}`.
3. Initialize state and git.

The result is **self-contained and portable** — it carries its own pinned copy of
the tooling. To upgrade it to a newer Solo, refresh its `.claude/` from a newer
`workspace/` template; product code and docs are untouched.

## Which surface am I on? — quick test

| If you're editing… | You're on… |
|---|---|
| `solo/*.py`, `tests/`, the root `CLAUDE.md`, framework `docs/` | **Framework** |
| `workspace/.claude/...` (a command, skill, agent, or workflow) | **Framework** (maintaining the template's tooling) |
| `docs/product`, `docs/research`, `docs/engineering`, `modules/`, product `src/` | **Workspace** |
| a `CLAUDE.md` next to a `solo.yaml` with real modules | **Workspace** |
