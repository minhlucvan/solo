# CLAUDE.md — Solo framework repo (not a solo project)

**This repo is the Solo *framework* — the tooling that builds products. It is not
itself a solo project.** The solo project — its operating manual and its full
`.claude/` tooling (commands, skills, agents, workflows) — lives in **`workspace/`**,
the template the installer scaffolds into every product.

- **Building a product?** You're in the wrong place. That's the *workspace* angle
  → read **`workspace/CLAUDE.md`** and follow **`docs/runbook.md`**.
- **Improving the framework?** That's here. Guidance below.

See **`docs/development-angles.md`** for the framework-vs-workspace split.

---

## Working on the framework

What lives here:

```
solo/        # Python package — the solo-* CLI tools (state, scout, spec, gate, ...)
tests/       # pytest suite
.claude/     # tooling SOURCE OF TRUTH — mirrored into workspace/.claude/ (a product's copy)
workspace/   # the product template: its own CLAUDE.md + bundled .claude/ tooling
scripts/     # sync-workspace-tooling.sh — mirror .claude/ into workspace/.claude/
docs/        # runbook, development-angles, docs-structure
```

Rules:

- **Don't build product features here** — build the *mechanism* that lets a
  workspace build them. A product feature belongs in a workspace.
- **TDD is the law.** Every change to `solo/` goes Red → Green → Refactor with a
  `pytest` in `tests/`. Gates: `uv run pytest`, `uv run ruff check solo/`,
  `uv run mypy solo/` — all green. For prompt/skill/agent Markdown, the "test" is a
  dry read-through against a real scenario (confirm every path/command exists).
- **`.claude/` is the source of truth; `workspace/.claude/` is its mirror.** After
  editing any command/skill/agent/workflow, run `scripts/sync-workspace-tooling.sh`
  and commit both (`--check` gates drift).
- **Public API.** The `solo-*` CLI JSON, the `.solo/state.json` schema, the
  interface-spec format, the `/solo:*` command names, and the `workspace/` template
  are consumed downstream — change deliberately and keep them stable or migrate all
  call sites.
- **Decision Ladder & safety** apply as everywhere: YAGNI → reuse → stdlib →
  platform → deps → one-liner → MVP; never cut input validation, state integrity,
  or secrets handling. Small because necessary, not golfed.

Before done: failing-first test now green (`pytest`+`ruff`+`mypy`); tooling synced
(`--check` clean); docs (`README.md`, `docs/runbook.md`, skill/command prose) match.
Report honestly — paste failing output; state verified-and-working plainly.
