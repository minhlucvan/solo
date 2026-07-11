# Runbook: Building a Full App with Solo

> **Audience**: The Product Owner / Domain Expert driving a Solo project.
> **Goal**: Take a raw idea *or* a finished product document and turn it into
> production-ready, multi-module software — end to end — using Solo's
> `/solo:*` commands and CLI tools.

Solo is an autonomous software company inside Claude Code. You decide **what**
and **why**; Solo decides **how** and executes. You review key artifacts at
natural boundaries and never have to write code, specs, or tests yourself.

This runbook is the operational playbook: what to run, in what order, what you
review at each gate, and how to recover when things stall.

> **Want to see it first?** A complete, runnable example project lives in
> [`examples/linkstash/`](../examples/linkstash/README.md) — two isolated
> modules behind an interface contract, a working CLI, passing tests, and every
> `solo-*` tool wired up. Run `uv sync` then follow its README.

---

## 0. Two Ways to Start

Solo supports two entry points. Both converge on the same pipeline after
planning.

| Starting point | What you have | Where you enter |
|---|---|---|
| **A — An idea** | A one-paragraph goal, a napkin sketch, a "wouldn't it be cool if…" | `/solo:init` → `/solo:research` → `/solo:plan` |
| **B — A product document** | A finished PRD, spec, or design doc | `/solo:init` → (skim/skip research) → `/solo:plan` |

The difference is only in how much of the **RESEARCH** phase you need. From
**PLAN** onward, the flow is identical.

```
IDEA → RESEARCH → ARCHITECT → DECOMPOSE → [per-module DEVELOP] → INTEGRATE → REVIEW → SHIP
  │        │           │           │              │                  │          │        │
init    research     plan  ─────────┘          develop           integrate   review    ship
```

Every phase is a checkpoint. You can stop after any phase and pick up later
with `/solo:resume`. After the first launch, new work runs through the
**[change loop](#after-launch--exploring--adding-new-features)** rather than
the full phase flow.

---

## Path A — From an Idea

Use this when all you have is a concept. Solo will do the domain research,
propose an architecture, and decompose the system for you.

### A1. Initialize the project — `/solo:init`

```
/solo:init --goal "Build a self-hosted read-later app with full-text search and AI summaries"
```

What Solo does:

- Creates `solo.yaml` (project name, version, goal)
- Writes `.solo/state.json` at phase `init`, status `done`
- Captures your goal in `docs/idea.md`
- Scaffolds `docs/interfaces/` and `modules/`
- Runs `git init`

**Your job**: If Solo asks clarifying questions about the goal, answer them.
The clearer the goal, the better the research. This is the **Goal Clarity**
gate.

### A2. Research the domain — `/solo:research`

```
/solo:research
```

Solo reads `docs/idea.md` and uses the `deep-research` skill to fan out web
searches, fetch sources, and adversarially verify claims. It writes:

- `docs/research/00-domain-overview.md`
- `docs/research/01-competitor-analysis.md`
- `docs/research/02-technology-assessment.md`
- `docs/research/03-architecture-tradeoffs.md`

**Your job (Research Quality gate)**: Read the summary Solo presents. If the
research missed a competitor, misjudged the tech landscape, or went down the
wrong path, tell it — it will dig deeper. Approve when the picture is right.
On approval the phase is marked `approved`.

> **Tip**: This is the cheapest place to correct course. A wrong assumption
> caught here saves you rework across every later phase.

Continue to **[PLAN](#the-plan-phase-architect--decompose)**.

---

## Path B — From a Product Document

Use this when you already have a PRD, functional spec, or design doc. You want
Solo to honor your document, not re-derive it.

### B1. Initialize with your document

```
/solo:init --goal "See docs/idea.md"
```

Then place your product document where Solo will read it:

- Put the canonical goal / mission in **`docs/idea.md`** (Solo always reads
  this first).
- Drop the full document into **`docs/research/`** (e.g.
  `docs/research/PRODUCT_SPEC.md`). Anything in `docs/research/` is treated as
  authoritative input to planning.

You can do this by asking Solo directly:

> "I have a full PRD. Save it to `docs/research/PRODUCT_SPEC.md`, extract the
> one-paragraph mission into `docs/idea.md`, then initialize the Solo project."

### B2. Research is optional

Because you already have a spec, you can:

- **Skip research entirely** — go straight to `/solo:plan`. Solo will read
  `docs/idea.md` + `docs/research/` and synthesize the brief from your
  document.
- **Or run a light `/solo:research`** — to fill gaps your document doesn't
  cover (competitor landscape, tech-stack validation). Ask Solo to "research
  only the open questions in the PRD, don't re-derive what's already
  specified."

Either way, the key is: your document lives in `docs/research/`, so PLAN
treats it as the source of truth.

Continue to **[PLAN](#the-plan-phase-architect--decompose)**.

---

## The PLAN Phase (Architect + Decompose)

`/solo:plan` is where both paths converge. It runs three sub-phases and stops
for your approval at each.

```
/solo:plan
```

### Phase 1 — Brief

Solo reads `docs/research/` + `docs/idea.md` and synthesizes
`.solo/spec/PROJECT_BRIEF.md`:

- Mission statement, non-negotiables, product perspective
- Milestones and exit gates
- Definition of done, out of scope

It auto-reviews and revises the brief, then presents it.

**Your job (Brief gate — `solo-state gate-approve brief`)**: This is the most
important review in the whole project. The brief is the contract for what gets
built. Confirm the mission, milestones, and "out of scope" list match your
intent before approving.

### Phase 2 — Architecture

Solo designs the system (C4 diagrams, data flow, tech stack) and writes
`docs/architecture.md`.

**Your job (Architecture Viability gate)**: Make the tradeoff decisions only a
domain expert can make (e.g. "Postgres vs SQLite", "monolith vs services").
Approve when the shape is right.

### Phase 3 — Module Decomposition

Solo identifies module boundaries and writes:

- `docs/interfaces/<provider>--<consumer>.md` — one interface spec per edge
- `docs/modules.md` — module catalog + dependency graph
- `.solo/spec/ROADMAP.md` — milestone → capability → module mapping
- `modules/<name>/` scaffolds, each with its own `solo.yaml`, `.solo/state.json`,
  `src/`, `tests/`, and `docs/interfaces/`

**Your job (Interface Completeness gate)**: Validate the module boundaries and
that every interface a module consumes is specified. Approve to mark
`decompose` as `approved`.

> **Why this matters**: Modules are developed in *complete isolation* against
> these interface specs. Module A never imports Module B's code — it develops
> against a **stub** generated from B's interface. Good interfaces here = zero
> coordination overhead later.

---

## The DEVELOP Phase

This is where Solo writes the actual software — fully autonomously, one module
at a time, in dependency order.

```
/solo:develop --all           # develop every module
/solo:develop --module core   # develop a single module
```

What Solo does:

1. Verifies DECOMPOSE is approved, marks `develop` in progress.
2. Discovers modules (`solo-scout .`) and sorts them topologically
   (`solo-deps .`).
3. For each module, runs the full change pipeline (`pipeline-driver`) inside
   `modules/<name>/`. That pipeline drives every capability through the
   **OpenSpec** lifecycle:

   ```
   PROPOSAL → DESIGN → 6-AXIS SPEC REVIEW → CONTRACT → HANDOFF
     → IMPLEMENT (TDD Red→Green) → CODE REVIEW → MERGE → ARCHIVE → PO-GATE
   ```

4. Modules at the same dependency level with no shared edges run **in
   parallel** (worktree-isolated).
5. Aggregates progress with `solo-status .`.

**Quality gates run automatically inside DEVELOP** (each with an auto-fix loop
before escalating to you):

| Gate | What it enforces |
|---|---|
| Spec 6-axis review | Structure, Clarity, Testability, Minimality, Consistency, Completeness |
| TDD Red | A failing test exists first |
| TDD Green | Code makes the test pass |
| Code review | Correctness, readability, architecture, security, performance |
| Security review | OWASP Top 10, input validation, secret handling |
| Suite gates | Toolchain gates (ruff/mypy/pytest, etc.) |
| Coverage | Meets `quality.min-coverage` in `solo.yaml` |

**Your job (PO Acceptance gate)**: At the end of each feature/milestone, Solo
presents delivered evidence against the product perspective. Accept, reject,
or give feedback. Rejections feed a bounded fix-forward loop.

> **Monitor progress any time** with `/solo:status` — it shows the current
> phase, per-module change counts, blocked modules (and why), and overall
> progress.

---

## The INTEGRATE Phase

Once modules are built in isolation, Solo wires them together.

```
/solo:integrate
```

What Solo does:

1. **Interface audit** — `solo-audit modules/<name> docs/interfaces/<spec>.md`
   for every module/interface pair. AST-level check that real exports match
   the contract. All must pass.
2. **Stub replacement** — swaps each consumer's stubs for the real provider
   implementations.
3. **Contract + round-trip + failure tests** — one per interface edge, in
   `integration/tests/`.
4. **E2E smoke test** — a full system scenario touching every module.
5. Writes `docs/integration-report.md`.

**Your job (Integration gate)**: Verify the end-to-end behavior matches what
you expected. Approve to mark `integrate` as `approved`.

---

## The REVIEW Phase

A full system audit before you ship.

```
/solo:review
```

Solo runs and writes:

- **Security review** → `docs/audit/security-review.md` (OWASP Top 10, input
  validation, secrets, dependency scan)
- **Documentation audit** → `docs/audit/documentation-audit.md` (README, API
  docs, architecture, CHANGELOG, ADRs)
- **Performance review** → `docs/audit/performance-review.md` (N+1 queries,
  unbounded loops, resource cleanup)

**Your job (System Audit gate)**: Triage findings by severity. Fix criticals,
defer minors. Approve when acceptable.

---

## The SHIP Phase

Cut the release.

```
/solo:ship --bump minor    # major | minor | patch (default: patch)
```

Solo:

1. Updates `CHANGELOG.md` from archived changes.
2. Bumps the version in `solo.yaml`.
3. Generates `RELEASE_NOTES.md`.
4. Git-tags the release (e.g. `v0.2.0`).

**Your job (Release Sign-off gate)**: Review the release artifacts and approve.
Phase `ship` is marked `done`.

---

## After Launch — Exploring & Adding New Features

The phase flow above (`init → … → ship`) builds the *first* version. Once you're
shipping, new work arrives as **single changes** rather than a whole-project
rebuild. Each new feature, fix, or improvement flows through Solo's OpenSpec
**change loop** — the same discipline the DEVELOP pipeline runs internally, but
driven one change at a time so you stay in control.

```
/solo:propose  →  /solo:spec  →  /solo:spec-pr  →  (merge)
     →  /solo:plan-change  →  /solo:implement  →  /solo:address-review
     →  /solo:merge-pr  →  /solo:archive
```

### 1. Propose the idea — `/solo:propose`
```
/solo:propose "Add OPML import so users can bring their RSS subscriptions"
```
Scaffolds `.solo/spec/changes/<change>/` with `proposal.md` (what / why /
depends-on / exit criterion), `design.md`, `tasks.md`, delta specs, and
`ui.md` if the change has a user-facing surface. This is where a raw idea
becomes a tracked unit of work.

### 2. Author + quality-assure the spec — `/solo:spec`
```
/solo:spec --change <change>
```
Drafts the spec, runs the **6-axis review** (Structure, Clarity, Testability,
Minimality, Consistency, Completeness), auto-revises, and writes
`review/REVIEW.md` with an **APPROVE / REVISE** verdict. You review the
contract *before* any code exists.

### 3. Land the contract — `/solo:spec-pr`
```
/solo:spec-pr --change <change>       # then merge the spec PR
```
Precondition: `REVIEW.md` = APPROVE and `solo-spec validate <change> --strict`
passes. Syncs the delta specs into canonical `.solo/spec/specs/`, opens a
**code-free spec PR**, and stops. Merging it makes the contract law — everything
downstream builds against it.

### 4. Plan the work — `/solo:plan-change`
```
/solo:plan-change --change <change>
```
Groups the change into a few TDD, single-toolchain work units under
`.handoff/<change>/`. Writes no code and no branch — it's a **reviewable
handoff** you can hand-edit before implementation.

### 5. Implement (TDD) — `/solo:implement`
```
/solo:implement --change <change>
```
Precondition: the spec PR is merged. Per unit: **Red → Green → one commit**.
Then Verify (per-toolchain gates via `solo-gate` + `solo-spec validate`),
Review (code-review + security), Evidence, Sync RECONCILE, CHANGELOG, and opens
the **code PR**. Stops at PR-opened — no auto-merge.

### 6. Address review — `/solo:address-review`
```
/solo:address-review --change <change>
```
For each actionable human review comment: edits on the branch, re-runs the
resolver-selected gates on touched files, makes a focused commit, replies to /
resolves the thread, then stops for re-review. Never merges.

### 7. Merge and archive — `/solo:merge-pr` → `/solo:archive`
```
/solo:merge-pr --change <change>      # auto-detects spec vs code PR
/solo:archive --change <change>       # move to changes/archive/YYYY-MM-DD-<change>/
```
`merge-pr` runs preflight (incl. changelog), merges, closes linked issues, and
fires the after-merge lifecycle. `archive` moves the change out of the active
set so `solo-spec list` stays clean.

> **Two PRs per change.** Solo deliberately separates the **spec PR**
> (contract-only, no code) from the **code PR** (implementation against the
> merged contract). Review the *what* before the *how*.

---

## Roadmap & Milestones

Your roadmap is a first-class artifact, produced at PLAN and steering
everything after it.

- **`.solo/spec/PROJECT_BRIEF.md`** — defines the **milestones** and their
  **exit gates** (e.g. `M0-foundation: "CLI can run"`, `M1-core: "Core API
  passes all scenarios"`).
- **`.solo/spec/ROADMAP.md`** — maps **milestone → capability → module**, so
  every module knows which milestone it serves.
- **`solo.yaml`** — declares milestones and their `depends-on` order, plus the
  modules that realize them.

```yaml
milestones:
  - name: M0-foundation
    exit-gate: "CLI can run"
    depends-on: []
  - name: M1-core
    exit-gate: "Core API passes all scenarios"
    depends-on: [M0-foundation]
```

**How the roadmap drives work:**

1. DEVELOP walks modules in dependency order (`solo-deps`) toward the current
   milestone's exit gate.
2. A **Milestone Exit gate** is a hard stop — Solo won't advance to the next
   milestone until the current one's exit criterion is met and you accept it.
3. New post-launch ideas become roadmap entries: propose them as changes
   (`/solo:propose`) and slot them under the milestone they extend.

**To evolve the roadmap**, edit `PROJECT_BRIEF.md` / `ROADMAP.md` (or ask Solo
to), then let the change loop realize the new entries. The roadmap is the
backlog; changes are how you burn it down.

---

## Progress Tracking

Solo tracks progress deterministically in `.solo/state.json` files — one at the
project root and one per module — so status is always accurate and resumable.

### The live dashboard — `/solo:status`
```
/solo:status
```
Aggregates every `modules/*/.solo/state.json` into one view:
current phase, per-module status with **change counts** (shipped vs pending),
**blocked modules** (and what they're `blocked_on`), pending modules, completed
modules, and **overall progress %**.

### What's tracked, and where

| Signal | Source | Read with |
|---|---|---|
| Project phase + timeline | root `.solo/state.json` | `solo-state read` |
| Per-module phase | `modules/<n>/.solo/state.json` | `solo-status .` |
| Shipped vs pending changes | `.solo/spec/changes/` | `solo-count <module>` |
| Active vs archived changes | `.solo/spec/changes/[archive/]` | `solo-spec list` |
| Gate approvals | `state.json` → `gates` | `solo-state read` |
| Blocked modules + reason | aggregated state | `solo-status .` |

### The state model

Each phase moves through validated transitions — invalid ones are rejected, so
the tracker never lies:

```
pending → in_progress → done → approved
             │
             ├→ blocked
             └→ failed → in_progress (retry)
```

Because state is persisted at every transition, you get **checkpoint/resume for
free**: close the session mid-DEVELOP and `/solo:resume` reconstructs exactly
where each module left off.

---

## Quality Gates in Depth

Solo enforces quality at every boundary. Most gates run **automatically with an
auto-fix loop** (typically up to 2 rounds) and only escalate to you when the
loop can't resolve them. The gates you personally sign off on are marked
**(you)**.

| Gate | Phase | Enforced by | On failure |
|---|---|---|---|
| Goal clarity **(you)** | IDEA | Solo → you | Asks more questions |
| Research quality **(you)** | RESEARCH | Your review | Deeper research |
| Architecture viability **(you)** | ARCHITECT | Your review | You redirect |
| Interface completeness | DECOMPOSE | `solo` validation | Auto-fix missing interfaces |
| Spec 6-axis review | DEVELOP | Parallel reviewers | Auto-revise (max 2) |
| TDD Red | DEVELOP | Test run | Auto-fix (write the failing test) |
| TDD Green | DEVELOP | Test run | Auto-fix (write the code) |
| Code review (5-axis) | DEVELOP | Parallel reviewers | Auto-fix (max 2) |
| Security review | DEVELOP | Security agents | Auto-fix or escalate |
| Suite gates | DEVELOP | Toolchain via `solo-gate` | Auto-fix (ruff/mypy/pytest…) |
| Coverage | DEVELOP | Coverage tool | Warn below `min-coverage` |
| PO acceptance **(you)** | DEVELOP | Your review | Fix-forward loop (max 2) |
| Milestone exit **(you)** | DEVELOP | Your review | Hard stop |
| Integration tests | INTEGRATE | Test run | Auto-fix or escalate |
| System audit **(you)** | REVIEW | AI + your triage | Fix critical, defer minor |
| Regression | SHIP | CI suite | Blocks release |

**The two review lenses, explained:**

- **Spec 6-axis review** (before code): Structure, Clarity, Testability,
  Minimality, Consistency, Completeness. Catches a bad *contract* before you
  pay to build it.
- **Code review 5-axis** (after code): correctness, readability, architecture,
  security, performance. Catches a bad *implementation* before it merges.

**The gate resolver — `solo-gate`.** Solo doesn't run every check on every
change. It maps `git diff --name-only` to just the gates the touched files need
(per toolchain), so a docs-only change doesn't run the full Python suite. This
is what keeps the auto-fix loops fast.

```
git diff --name-only main...HEAD | solo-gate --stdin --json
```

**Configure the bar** in `solo.yaml`:
```yaml
quality:
  min-coverage: 90
  type-check: strict
  lint: ruff
```

---

## Everyday Operations

### Check status
```
/solo:status
```
Unified dashboard: current phase, per-module status + change counts, blocked
modules, overall progress %.

### Resume after a break
```
/solo:resume
```
Reads `.solo/state.json`, finds where each module left off, and dispatches to
the right phase. Because every phase transition is checkpointed, **work is
never lost** — you can close the session mid-develop and pick up cleanly.

### Underlying CLI tools (Solo runs these for you)

You rarely call these directly, but they explain what Solo is doing:

| Tool | Purpose |
|---|---|
| `solo-state` | Read/advance `.solo/state.json` with validated phase transitions |
| `solo-scout` | Discover `modules/*/solo.yaml` |
| `solo-deps` | Topological sort of modules |
| `solo-status` | Aggregate all module states |
| `solo-stub` | Generate a stub from an interface spec |
| `solo-audit` | Verify source exports match an interface contract |
| `solo-count` | Count shipped vs pending changes in a module |
| `solo-spec` | OpenSpec change lifecycle (new / validate / archive) |

---

## End-to-End Example

### From an idea

```
/solo:init --goal "Build a self-hosted read-later app with full-text search and AI summaries"
/solo:research                 # review + approve the research
/solo:plan                     # approve brief → architecture → modules
/solo:develop --all            # autonomous build; accept at PO gates
/solo:integrate                # wire modules, approve integration
/solo:review                   # triage audit findings
/solo:ship --bump minor        # sign off on the release
```

### From a product document

```
# 1. Save your PRD into the project
#    → docs/research/PRODUCT_SPEC.md   (full document, authoritative)
#    → docs/idea.md                    (one-paragraph mission)
/solo:init --goal "See docs/idea.md"

# 2. (optional) research only the gaps your PRD leaves open
/solo:research

# 3. plan reads your PRD as source of truth
/solo:plan                     # approve brief → architecture → modules
/solo:develop --all
/solo:integrate
/solo:review
/solo:ship --bump minor
```

---

## Gate Cheat-Sheet

Solo escalates to you only at these boundaries. Everything else is automated
with auto-fix loops.

| Phase | Your decision | Approve with |
|---|---|---|
| IDEA | Is the goal clear? | Answer clarifying questions |
| RESEARCH | Is the research right? | Approve summary |
| ARCHITECT | Are the tradeoffs right? | Approve architecture |
| DECOMPOSE | Are the module boundaries + interfaces complete? | Approve decomposition |
| DEVELOP | Does each feature meet the product perspective? | Accept at PO gate |
| INTEGRATE | Does it work end-to-end? | Approve integration report |
| REVIEW | Which findings block the release? | Triage audit |
| SHIP | Ship it? | Sign off |

---

## Troubleshooting

| Symptom | What to do |
|---|---|
| A module is `blocked` | Run `/solo:status` — it lists `blocked_on`. Usually a dependency module isn't `done` yet. Develop the dependency first (`solo-deps` gives the order). |
| Research went the wrong way | Re-run `/solo:research` with specific corrections; approve only when right. |
| Interface drift during develop | The DEVELOP pipeline's Sync RECONCILE step catches a contract that drifted mid-implementation and stops. Re-approve the spec, then continue. |
| Integration audit fails | `solo-audit` shows `exports_missing`. The module's real code doesn't match its interface spec — fix the module, not the spec. |
| Lost track of where you are | `/solo:resume` reconstructs state from `.solo/state.json` and continues. |

---

## Key Principles to Remember

1. **You are the Product Owner.** Solo is the engineering team. Direct at
   gates; don't micromanage the build.
2. **The brief is the contract.** Get `PROJECT_BRIEF.md` right — everything
   downstream derives from it.
3. **Interfaces before implementation.** Modules develop in isolation against
   specs, so good interfaces at DECOMPOSE eliminate coordination pain later.
4. **Every phase is a checkpoint.** Stop any time; `/solo:resume` picks up
   exactly where you left off.
5. **Correct early.** A fix at RESEARCH or BRIEF costs minutes; the same fix at
   SHIP costs a rebuild.
