# Unify CLI to Solo — Migration Plan

> **Status**: ✅ FULLY IMPLEMENTED | **Branch**: `claude/unify-cli-to-solo-zpvp0t` | **Last Updated**: 2026-07-11
>
> Everything is unified under `solo`. Beyond the original default-scope execution
> (D1/D2/D3 brand sweep), all follow-ups are now done:
> - **JS lib → Python CLI**: `solo-spec.js`/`gate-resolver.js`/`templates.js`/`tag-resolver.js`
>   ported into the `solo` package (`solo-spec` / `solo-gate` / `solo-template` / `solo-tags`);
>   `.claude/workflows/lib/` deleted; ~78 call sites rewired to bare console scripts.
> - **D1-alt**: pipeline config folded into `solo.yaml` (`pipeline:` section).
> - **D2-alt**: `openspec/` → `.solo/spec/`, DISTRIBUTED (per-module `.solo/spec/`), with a
>   `**/.solo/*` + `!**/.solo/spec/` gitignore carve-out so the contract stays tracked at any depth.
> - **Skills**: `openspec-propose`/`openspec-sync-specs` → `solo-propose`/`solo-sync-specs`.
> - **Commands**: change-level `/solo:*` prompts authored (propose, spec, spec-pr, plan-change,
>   implement, address-review, merge-pr, archive, template).
>
> `mzspec`=0, `opsx`=0, `openspec.js`=0, `openspec/`(path)=0 across `.claude/`; 31 tests green;
> `solo-spec`/`solo-gate`/`solo-template`/`solo-tags` run. The "OpenSpec" *methodology* name is kept.
>
> Goal: collapse the three competing brand namespaces (`openspec`, `mzspec`/`mxspec`, `solo`)
> that currently coexist in this repo into a **single `solo` surface**, matching the vision
> described in `README.md` and `PRD.md`.

---

## 1. Why this is needed

The README and PRD describe a clean, `solo`-branded autonomous-SDLC framework. The actual
`.claude/` infrastructure underneath is the inherited **mzspec + OpenSpec** pipeline, wrapped by
a thin new `/solo:*` command layer. Everything those commands call underneath is still
mzspec/openspec-branded. The result is three overlapping naming systems.

### 1.1 Current brand inventory

| Layer | Brand | Concrete surfaces | Files |
|---|---|---|---|
| **Spec contract** | `openspec` | `openspec/` dir, `.openspec.json`, `node .claude/workflows/lib/openspec.js` CLI (init/new/validate/status/list/archive/gh/instructions), `openspec validate --strict` (35+ call sites), skills `openspec-propose` / `openspec-sync-specs` | 37 |
| **Pipeline framework** | `mzspec` / `mxspec` | `.claude/.mzspec-version`, `mzspec.config.json` (gate resolver + tags + taskSources, 16 refs), the workflow `.js` scripts, installer references | 14 |
| **Command namespace** | `opsx` | `/opsx:*` slash commands referenced throughout skills (~220 refs): `propose`, `spec`, `spec-pr`, `ship-plan`, `ship-code`, `ship-pr`, `address-review`, `archive`, `sync`, `merge-pr`, `explore`, `debug`, `concept`, `template-*` | 29 |
| **Target brand** | `solo` | `solo/` Python pkg + `solo-*` CLIs, `/solo:*` commands (init/research/plan/develop/integrate/review/ship/status/resume), `solo.yaml`, `.solo/state.json`, `solo-sdlc` on PyPI | — |

### 1.2 The disconnect

- `/solo:*` commands exist as prompts, but they orchestrate `pipeline-driver` / `ship-code` /
  `spec-pr` workflows that are internally mzspec/openspec-branded.
- Skills instruct agents to run `/opsx:propose`, `openspec validate`, and read `mzspec.config.json`
  — none of which are `solo`-branded.
- A reader of the README expects `solo …` everywhere; the running system says `opsx`, `openspec`,
  and `mzspec`.

---

## 2. Target unified surface

Everything the user or an agent touches is spelled `solo`.

| Concern | Old | New |
|---|---|---|
| Version marker | `.claude/.mzspec-version` | `.claude/.solo-version` |
| Pipeline config | `mzspec.config.json` | `solo.config.json` |
| Spec CLI | `node .claude/workflows/lib/openspec.js <cmd>` | `node .claude/workflows/lib/solo-spec.js <cmd>` |
| Spec validate call | `openspec validate "<change>" --strict` | `solo spec validate "<change>" --strict` |
| Change lifecycle commands | `/opsx:*` | `/solo:*` (see §3.2 collision handling) |
| Spec directory | `openspec/` | **Decision D2 — default: keep `openspec/`** |
| Python CLIs | `solo-*` (already correct) | unchanged |

---

## 3. Key decisions

Three decisions determine the blast radius. Defaults are chosen for **lowest risk**; flip any of
them before execution.

### D1 — Pipeline config file
- **Default: rename `mzspec.config.json` → `solo.config.json`** (keep it a standalone JSON:
  gate resolver / tags / taskSources). Minimal change to `load-config.js` (`CONFIG_NAME` constant)
  plus 16 reference updates.
- Alternative: fold pipeline config into `solo.yaml`. Cleaner single source of truth, but
  requires teaching `load-config.js` to parse YAML and migrating the schema — larger, riskier.

### D2 — The `openspec/` directory
- **Default: keep `openspec/` as-is.** OpenSpec is a recognizable external spec convention, and the
  name appears in 50+ hardcoded paths across workflows plus the `openspec.js` CLI path constants and
  the README/PRD diagrams. Rebrand the CLI/config/commands *around* it, leave the on-disk dir.
- Alternative: rename to `.solo/spec/` (or `solo-spec/`). Fully solo-branded on disk, but touches
  50+ hardcoded paths, the CLI constants (`OPENSPEC_DIR`, `CHANGES_DIR`, …), and every doc diagram.
  Recommend deferring to a dedicated follow-up change if wanted.

### D3 — `/opsx:` → `/solo:` namespace collision
The `/opsx:*` change-lifecycle commands must move into the `/solo:*` namespace, but two names
already mean different things there:

| `/opsx:` (per-change) | `/solo:` today (project-level) | Resolution |
|---|---|---|
| `/opsx:ship` (implement one change) | `/solo:ship` (version bump + release the project) | Rename per-change work to **`/solo:implement`**; keep `/solo:ship` = release |
| `/opsx:review` (n/a) | `/solo:review` (full system audit) | No conflict |

- **Default mapping** (per-change lifecycle → `/solo:`):
  - `/opsx:propose` → `/solo:propose`
  - `/opsx:spec` → `/solo:spec`
  - `/opsx:spec-pr` → `/solo:spec-pr`
  - `/opsx:ship-plan` → `/solo:plan-change` *(avoids clash with project `/solo:plan`)*
  - `/opsx:ship-code` → `/solo:implement`
  - `/opsx:ship` (implement+PR) → `/solo:implement`
  - `/opsx:ship-pr` → `/solo:code-pr`
  - `/opsx:address-review` → `/solo:address-review`
  - `/opsx:archive` → `/solo:archive`
  - `/opsx:sync` → `/solo:sync`
  - `/opsx:merge-pr` → `/solo:merge-pr`
  - `/opsx:explore` → `/solo:explore`
  - `/opsx:debug` → `/solo:debug`
  - `/opsx:concept` → `/solo:concept`
  - `/opsx:template-*` → `/solo:template-*`

> Note the two-tier model this creates under one namespace: **project-level** commands
> (`init`, `research`, `plan`, `develop`, `integrate`, `review`, `ship`, `status`, `resume`) drive
> the whole SDLC; **change-level** commands (`propose`, `spec`, `implement`, `archive`, …) drive a
> single OpenSpec change inside a module. `/solo:develop` invokes the change-level pipeline
> internally. This is worth documenting explicitly in the README so the two tiers aren't confused.

---

## 4. Execution plan (phased, each phase independently committable)

### Phase 0 — Guardrail
- [ ] Confirm `uv run pytest` is green on the branch before any edits (baseline: 17 tests).
- [ ] Snapshot the reference counts (`mzspec`=14 files, `opsx`=29, `openspec`=37) to verify the sweep.

### Phase 1 — Config + version marker (D1 default)
- [ ] `git mv .claude/.mzspec-version .claude/.solo-version`
- [ ] `git mv mzspec.config.template.json solo.config.template.json` *(if present)*; update
      `load-config.js` `CONFIG_NAME = 'solo.config.json'` and its error-message installer hint.
- [ ] Sweep `mzspec.config.json` → `solo.config.json` across `.claude/` (16 refs) and any
      `mzspec.config.template.json` → `solo.config.template.json`.
- [ ] Update `.claude/skills/tag-system/SKILL.md` and `ATTRIBUTION.md` config references.

### Phase 2 — Spec CLI rebrand (keeps `openspec/` dir, D2 default)
- [ ] `git mv .claude/workflows/lib/openspec.js .claude/workflows/lib/solo-spec.js`
- [ ] Rebrand its header/usage banner (`native OpenSpec CLI replacement for mzspec` →
      `solo spec — spec contract CLI`). Leave the `OPENSPEC_DIR`/path constants pointing at
      `openspec/` (D2 default).
- [ ] Update every `node .claude/workflows/lib/openspec.js` invocation → `…/solo-spec.js`
      (workflows + skills).
- [ ] Rewrite prose `openspec validate "<change>" --strict` → `solo spec validate "<change>" --strict`
      (35+ call sites across skills). Keep the underlying behaviour identical.

### Phase 3 — Command namespace (D3 default)
- [ ] Add the change-level command prompts under `.claude/commands/solo/` (`propose.prompt.md`,
      `spec.prompt.md`, `implement.prompt.md`, `archive.prompt.md`, `address-review.prompt.md`,
      `sync.prompt.md`, `merge-pr.prompt.md`, …), each dispatching to the existing workflow script.
- [ ] Sweep `/opsx:<x>` → `/solo:<mapped>` per §D3 across all 29 files.
- [ ] Grep for any lingering `opsx` token; expect zero after the sweep.

### Phase 3.5 — Workflow lib layer (`.claude/workflows/lib/`, 8 files)

The lib layer holds the functional landmines. Split into three buckets:

**A — functional (breaks the pipeline if missed):**
- [ ] `git mv .claude/workflows/lib/openspec.js .claude/workflows/lib/solo-spec.js`; update the
      **~40 hardcoded `node .claude/workflows/lib/openspec.js …` call sites** (8 workflow scripts +
      `spec-review-and-quality`/`openspec-sync-specs`/`openspec-propose` skills + `discover.js:242`).
- [ ] `load-config.js:19` → `CONFIG_NAME = 'solo.config.json'`. `gate-resolver.js` imports
      `loadConfig` from here, so this single edit propagates to the gate resolver automatically.
- [ ] **`templates.js:50` → `path.join(dir, 'solo.config.json')`.** THE LANDMINE — `templates.js`
      does *not* use `load-config.js`; it has its own config lookup. The config-name change must be
      applied in **two** code sites, not one.
- [ ] `discover.js:242` — the default always-gate `cmd` string embeds `…/openspec.js validate`;
      it must track the `solo-spec.js` rename or fallback gate resolution emits a broken command.

**B — `openspec/` directory paths — KEPT under D2 default (no change):**
`hook-engine.js` (`openspec/hooks/…`), `run-hook.js`, `templates.js` `DEFAULT_DIR`,
`gate-resolver.js` `openspec/hooks/resolve-gates`, `discover.js` `metaPrefixes`. These are on-disk
paths, not brand mentions. *If D2 is flipped to rename the dir, all of these become functional edits
plus the `OPENSPEC_DIR`/`CHANGES_DIR`/`SPECS_DIR` constants in `solo-spec.js`.*

**C — cosmetic prose/comments (fold into Phase 4):**
`load-config.js` error strings, `gate-resolver.js` header, `run-hook.js` header, `tag-resolver.js:21`,
`discover.js:5`, `templates.js:22` (`/opsx:template-*` → `/solo:template-*`).

### Phase 4 — Skill/workflow prose sweep
- [ ] Replace "mzspec pipeline" / "mzspec-driven" / "the mzspec flow" → "solo pipeline" / "solo flow".
- [ ] Rebrand workflow `.js` header comments that name `mzspec`/`opsx`.
- [ ] Update `.claude/skills/using-agent-skills/SKILL.md` and `orchestrator/SKILL.md` lifecycle
      diagrams to the `/solo:*` names.

### Phase 5 — Docs reconciliation
- [ ] Update `README.md` — the command tables already use `/solo:*`; add the change-level tier
      (§3.2 note) and the config/CLI renames.
- [ ] Update `PRD.md` §5.1 skill categories and any `mzspec`/`openspec` CLI mentions.
- [ ] Fix the `openspec-propose` / `openspec-sync-specs` skill *names* only if we decide to rename
      skills (out of default scope — skills keep their names; they're internal).

### Phase 6 — Verify
- [ ] `uv run pytest` still green (Python package untouched by the rename — sanity check).
- [ ] `node .claude/workflows/lib/solo-spec.js --help` (or `status`) runs.
- [ ] `grep -rn "mzspec\|opsx" .claude` returns zero. `grep -rn "openspec" .claude` returns only the
      intentional `openspec/` directory-path references (D2 default) — no CLI/brand mentions.
- [ ] Commit per phase; push to `claude/unify-cli-to-solo-zpvp0t`.

---

## 5. Risk & rollback

- **Behaviour-preserving:** every change is a rename or a string substitution. No control flow in
  the Python package or workflow `.js` logic changes. The 17-test suite is a fast regression guard.
- **Biggest risk:** a missed call site leaves a workflow invoking a script path that no longer
  exists (the ~40 `openspec.js` hardcodes), or `templates.js` silently keeps reading the old
  `mzspec.config.json`. Mitigated by the Phase-6 zero-grep gate.
- **Rollback:** each phase is one commit; `git revert` restores the prior brand cleanly.
- **Deferred (not in default scope):** renaming the `openspec/` directory (D2 alt), folding config
  into `solo.yaml` (D1 alt), renaming the internal skills. Each is a clean follow-up change.

---

## 6. Reference counts (baseline for the sweep)

```
mzspec:   14 files
opsx:     29 files
openspec: 37 files  (many are intentional openspec/ dir paths — kept under D2 default)
```

Post-migration target: `mzspec` = 0, `opsx` = 0, `openspec` = only directory-path references.
