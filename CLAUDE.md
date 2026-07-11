# CLAUDE.md — Solo Framework Development Manual

This repo is the **Solo framework** — the tooling that builds products, not a
product itself. Working here is one of **two development angles**; know which one
you're in:

| Angle | Where | What you touch | Manual |
|---|---|---|---|
| **Framework** (you are here) | this repo | `solo/` Python package, `.claude/` commands·skills·agents, `workspace/` template | **this file** |
| **Workspace** (the product) | a scaffolded project | `docs/`, `modules/`, product code | `workspace/CLAUDE.md` (installed as the product's root `CLAUDE.md`) |

Don't build product features here; build the *tools and templates* that let a
workspace build them. See `docs/development-angles.md`.

The two constants hold in both angles: **be lazy about the solution, never lazy
about reading**, and **prove it with a test — "seems right" is not done.**

---

## What lives here

```
solo/                     # Python package — the solo-* CLI tools (state, scout, spec, gate, ...)
tests/                    # pytest suite for the package
.claude/
├── commands/solo/        # /solo:* slash commands (prompt-driven phases)
├── skills/               # engineering skills loaded per phase
├── agents/               # subagents: product-owner, researcher, architect, developer
└── workflows/            # .js orchestration (pipeline-driver, ship-code, ...)
workspace/                # the product TEMPLATE the installer scaffolds
├── CLAUDE.md             #   the product's operating manual (has {{PLACEHOLDERS}})
└── .claude/              #   bundled MIRROR of the tooling (kept in sync via scripts/)
scripts/                  # sync-workspace-tooling.sh — mirror .claude/ into workspace/.claude/
docs/                     # framework docs: runbook, development-angles, docs-structure
```

Changes to `workspace/` and `.claude/` ship to every new project via the
`workspace-install` skill (`/solo:init`). Treat them as public API.

**`workspace/.claude/` is a bundled MIRROR of `.claude/` tooling** (commands,
skills, agents, workflows, hooks). `.claude/` is the source of truth. After
editing any tooling, run `scripts/sync-workspace-tooling.sh` to re-mirror it, and
commit both. `scripts/sync-workspace-tooling.sh --check` fails if they drift — use
it as a gate.

---

## 1. How to work here (autonomous, but scoped)

Drive changes end to end and lean on the tests as your safety net. But this is
*infrastructure* — a broken command or skill breaks every downstream project, so:

- **Make reversible calls** and state the assumption in one line; don't stop to
  ask permission for obvious defaults.
- **Respect the contract.** The `solo-*` CLI JSON outputs, the `.solo/state.json`
  schema, the interface-spec format, and the `/solo:*` command names are consumed
  by workflows and users. Change them deliberately, update all call sites, and
  keep them backward-compatible where you can.
- **Framework vs workspace.** If a change is really about *building a product*, it
  belongs in a workspace, not here. Here you change the *mechanism*.

## 2. TDD Is the Law

Every change to the Python package goes Red → Green → Refactor.

- **RED** — write a failing `pytest` in `tests/` first; run it, confirm it fails.
- **GREEN** — minimum code in `solo/` to pass.
- **REFACTOR** — clean only what you touched, tests stay green.
- **Bugs** — reproduce with a failing test before fixing.
- Gates: `uv run pytest`, `uv run ruff check solo/`, `uv run mypy solo/` — all green.

For prompt/skill/agent Markdown (no unit test), the "test" is a **dry read-through
against a real scenario**: walk the steps as if executing them and confirm every
referenced path, command, and file actually exists.

## 3. The Decision Ladder (apply after understanding)

YAGNI → reuse the codebase → standard library → native platform → installed deps →
one-liner → minimum viable implementation. Stop at the first rung that solves it.
The code stays small because it's **necessary, not golfed**.

- **No premature abstraction** in the tooling either — don't add a config layer or
  plugin system to a CLI until a second real caller needs it.
- **Boring beats clever.** These tools are read far more than they're written.

## 4. Product Over Engineering (of the tooling)

The "product" here is a *great building experience* for workspace projects.

- **Thinnest tool that works.** A prompt-driven command beats a bespoke `.js`
  workflow unless orchestration genuinely needs determinism.
- **Every changed line traces to a real workspace need.** If you can't name the
  project pain it removes, delete it.
- **Docs are part of the tool.** A command/skill nobody can follow is broken; keep
  `README.md`, `docs/runbook.md`, and the skill/command prose in sync with behavior.

## 5. Surgical & Explicit

Change only what the task needs; match surrounding style; read the file and its
neighbors before editing. Convert vague asks into verifiable goals
("add X" → "write the failing test for X, then pass it").

## 6. Safety Is Never on the Chopping Block

Even in tooling: validate inputs at CLI/parse boundaries, never corrupt a user's
`.solo/state.json` or product files (the installer must not clobber product code),
no secrets in code. Brevity applies to effort and scope, never to safety.

## 7. When to Stop and Ask

Escalate only for: an **irreversible/expensive** change to a public contract
(state schema, CLI output, command names, the `workspace/` template) with no
obvious default; genuinely **contradictory** requirements; or a gate failing for a
reason **outside the change's scope**. Otherwise decide, note it, keep moving.

## 8. Self-Check Before Done

- [ ] Would an experienced engineer call this over-complicated? (Simplify.)
- [ ] Does every changed line trace to a real workspace/framework need?
- [ ] Failing-first test now passes; `pytest` + `ruff` + `mypy` green?
- [ ] For prompt/skill/agent edits: did I read-through against a real scenario and
      confirm every path/command exists?
- [ ] Did I keep the public contracts (state, CLI JSON, command names, template)
      stable or migrate all call sites?
- [ ] If I touched `.claude/` tooling: did I run `scripts/sync-workspace-tooling.sh`
      so `workspace/.claude/` matches (`--check` green)?
- [ ] Docs (`README.md`, `docs/runbook.md`, skill/command prose) updated to match?

Report honestly: paste failing output on failure; state verified-and-working
plainly with the command you ran.

---

## Quick Reference

- **Toolchain:** `uv sync`, `uv run pytest`, `uv run ruff check solo/`, `uv run mypy solo/`.
- **Solo CLIs:** `solo-state`, `solo-scout`, `solo-deps`, `solo-status`, `solo-stub`,
  `solo-audit`, `solo-spec`, `solo-gate`, `solo-template`, `solo-tags`.
- **Orientation:** `README.md`, `PRD.md`, `docs/runbook.md`, `docs/development-angles.md`.
- **Skills index:** `.claude/skills/using-agent-skills/SKILL.md`.

**The one-line test:** *You improved the tool with the smallest necessary change,
it has a passing test (or a verified read-through), and every downstream workspace
still works.*
