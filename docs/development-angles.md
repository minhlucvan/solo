# Two Development Angles: Framework vs Workspace

Solo cleanly separates two kinds of work. They use different directories,
different `CLAUDE.md` manuals, and different mindsets. Knowing which one you're in
prevents the most common confusion — editing the tool when you meant to build the
product, or vice versa.

```
┌──────────────────────────────┐        install         ┌──────────────────────────────┐
│   ANGLE 1 — SOLO FRAMEWORK    │  ───────────────────▶  │   ANGLE 2 — WORKSPACE        │
│   (the tooling)              │   /solo:init copies     │   (the product)              │
│                              │   workspace/ + tooling  │                              │
│  solo/         Python CLIs   │                         │  CLAUDE.md   product manual  │
│  .claude/      commands,     │                         │  docs/       product/research│
│               skills, agents │                         │              /engineering    │
│  workspace/    the template  │                         │  modules/    the code        │
│  CLAUDE.md     framework      │                         │  .claude/    installed tools │
│               dev manual     │                         │  solo.yaml   config          │
└──────────────────────────────┘                         └──────────────────────────────┘
        you improve the tool                                  the tool builds the product
```

## Angle 1 — Developing the Solo framework

**Where:** this repository. **Manual:** the repo's root `CLAUDE.md`.

You are improving the *mechanism*: the `solo-*` Python CLIs (`solo/` + `tests/`),
the `/solo:*` commands, the skills, the subagents, and the `workspace/` template
that gets scaffolded into new projects.

- Work is TDD against `pytest`; gates are `pytest` + `ruff` + `mypy`.
- `workspace/` and `.claude/` are **public API** — a change here ships to every new
  project on its next install. Keep the contracts (state schema, CLI JSON,
  command names, template shape) stable or migrate call sites.
- If your change is really about building a product feature, it belongs in a
  workspace, not here.

## Angle 2 — Building a workspace (product)

**Where:** a project scaffolded by `/solo:init`. **Manual:** that project's root
`CLAUDE.md` (installed from `workspace/CLAUDE.md`).

You are building the *product*: running discovery → plan → develop → integrate →
review → ship on your app. You never edit the tooling under `.claude/` here — you
*use* it.

- Work follows the pipeline in [`runbook.md`](runbook.md).
- Docs live in the standard tree ([`docs/README.md`](README.md)).
- Product code lives in `modules/`, developed test-first behind interface contracts.

## The bridge: installation

`/solo:init` (backed by the `workspace-install` skill) is the one-way bridge from
Angle 1 to Angle 2:

1. Copies the whole `workspace/` template → the new project — its own `CLAUDE.md`,
   `docs/`, `solo.yaml`, `modules/`, **and the bundled `.claude/` tooling**
   (commands, skills, agents, workflows, hooks). One copy; no separate fetch.
2. Fills `{{PROJECT_NAME}}` / `{{PROJECT_GOAL}}`.
3. Initializes state and git.

The resulting workspace is **self-contained and portable** — it carries its own
pinned copy of the tooling. To upgrade a workspace to a newer Solo, re-run
`/solo:init` in it: only the `.claude/` tooling refreshes; product code and docs
are untouched.

> **Framework maintainers:** `workspace/.claude/` is a *mirror* of `.claude/`.
> `.claude/` is the source of truth — after editing any command/skill/agent/
> workflow, run `scripts/sync-workspace-tooling.sh` (and `--check` in CI) so the
> template ships the latest tooling.

## Which am I in? — quick test

| If you're editing… | You're in… |
|---|---|
| `solo/*.py`, `tests/`, `.claude/commands`, `.claude/skills`, `.claude/agents`, `workspace/` | **Framework** |
| `docs/product`, `docs/research`, `docs/engineering`, `modules/`, product `src/` | **Workspace** |
| the root `CLAUDE.md` of a repo that also has `solo/` and `workspace/` | **Framework** |
| a `CLAUDE.md` next to a `solo.yaml` with real modules | **Workspace** |
