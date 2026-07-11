# Solo — Autonomous Software Company in a Claude

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.11%2B-blue)](https://www.python.org/)
[![GitHub](https://img.shields.io/badge/github-minhlucvan%2Fsolo-8da0cb?logo=github)](https://github.com/minhlucvan/solo)

**Solo** is a complete infrastructure for autonomous, goal-driven software development. It transforms a product idea into production-ready software by orchestrating Claude Code agents through the entire SDLC — research, architecture, module decomposition, implementation, integration, review, and shipping. Each module is developed in isolation behind interface contracts, then integrated in a dedicated phase.

Solo is not just a CLI. It is a **full-stack SDLC framework** comprising:

- **Python CLI tools** — deterministic state machine, module discovery, stub generation, interface auditing
- **Claude Code workflows** — agent orchestration scripts that drive each lifecycle phase
- **Agent definitions** — structured agent configurations with model, tools, and skill references
- **Skills** — composable domain knowledge injected into agent prompts
- **Slash commands** — user-facing `/solo:*` commands that trigger workflows
- **OpenSpec contract system** — spec-first development with 6-axis review
- **Multi-module engine** — isolated module development behind interface contracts
- **Integration orchestrator** — wires independently-developed modules together

### Two development angles

Solo separates the **framework** (this repo — the tooling: `solo/`, `.claude/`,
and the `workspace/` template) from a **workspace** (the product you build with
it). `/solo:init` installs a self-contained workspace from the `workspace/`
template and copies the tooling into it. The two use different `CLAUDE.md`
manuals and different mindsets — see **[docs/development-angles.md](docs/development-angles.md)**.

---

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    User Interface                             │
│  `/solo:init` `/solo:research` `/solo:plan`                  │
│  `/solo:develop` `/solo:integrate` `/solo:ship`              │
└──────────────────────┬──────────────────────────────────────┘
                       │
┌──────────────────────▼──────────────────────────────────────┐
│              Claude Code Workflows (.js)                     │
│  solo-init │ solo-research │ solo-plan │ solo-develop        │
│  solo-integrate │ solo-review │ solo-ship                    │
│                                                              │
│  Uses: agent(), parallel(), pipeline(), phase(), workflow()  │
└──────────────────────┬──────────────────────────────────────┘
                       │
┌──────────────────────▼──────────────────────────────────────┐
│              Python CLI Tools (solo-*)                        │
│  solo-state  │ solo-scout │ solo-deps │ solo-status          │
│  solo-stub   │ solo-audit │ solo-count                       │
│  solo-spec   │ solo-gate  │ solo-template │ solo-tags         │
└──────────────────────┬──────────────────────────────────────┘
                       │
┌──────────────────────▼──────────────────────────────────────┐
│              Skill System (.claude/skills/)                   │
│  spec-review-and-quality │ code-review-and-quality            │
│  test-driven-development │ security-and-hardening             │
│  incremental-implementation │ git-workflow-and-versioning    │
│  solo-propose │ solo-sync-specs │ ...                 │
└──────────────────────┬──────────────────────────────────────┘
                       │
┌──────────────────────▼──────────────────────────────────────┐
│              OpenSpec Contract System                         │
│  proposal.md → design.md → 6-axis review → REVIEW.md         │
│  → delta specs → canonical specs → handoff → ship → archive  │
└──────────────────────┬──────────────────────────────────────┘
                       │
┌──────────────────────▼──────────────────────────────────────┐
│              Multi-Module Engine                              │
│  modules/core/.solo/    modules/api/.solo/    integration/    │
│  isolated development   interface contracts   wiring phase    │
└─────────────────────────────────────────────────────────────┘
```

---

## Quick Start

### Install

```bash
# Install the Python tooling
pip install solo-sdlc
# Or: uv add solo-sdlc
```

### Initialize a Project

```bash
# Create a new Solo project
mkdir my-project && cd my-project
solo-state write --project my-project --phase init --status done
mkdir -p modules/core modules/api docs/interfaces
```

### Use the Tools

```bash
# Track development state
solo-state enter research
# ... do research work ...
solo-state complete research --status done --note "research complete"

# Discover modules
solo-scout .                    # List all modules with dependency info
solo-deps .                     # Dependency-ordered module list
solo-status .                   # Aggregate status dashboard

# Generate stubs from interface specs
solo-stub docs/interfaces/core--search.md --output modules/api/stubs/

# Audit interface compliance
solo-audit modules/core docs/interfaces/core--search.md

# Count shipped changes
solo-count modules/core
```

---

## Project Structure

This is the layout of a **workspace** (a product project) that `/solo:init`
installs. The **framework repo** itself additionally holds `solo/` (the Python
package), `tests/`, and `workspace/` (the template this layout is scaffolded from).

```
my-project/
├── solo.yaml                     # Parent orchestrator config
├── CLAUDE.md                     # Autonomous solo-builder operating manual (from init)
├── .solo/
│   └── state.json                # Parent state (decompose, integrate, review, ship)
│
├── docs/                         # Standard structure (see docs/README.md)
│   ├── idea.md                   # The seed idea
│   ├── product/                  # Product Owner: brief, prd, personas, user-stories
│   ├── research/                 # Researcher: market-landscape, competitor, technical-approach
│   ├── engineering/              # Architect: architecture, tech-stack, decisions/
│   │   └── interfaces/           # Canonical interface specs (source of truth)
│   └── audit/                    # Brownfield only: current-state of an existing codebase
│
├── modules/                      # Isolated module projects
│   ├── core/
│   │   ├── solo.yaml             # Module-specific config
│   │   ├── .solo/state.json      # Module state (spec, develop, archive)
│   │   ├── .solo/spec/
│   │   │   ├── PROJECT_BRIEF.md
│   │   │   ├── ROADMAP.md
│   │   │   ├── specs/
│   │   │   ├── changes/
│   │   │   └── changes/archive/
│   │   ├── docs/interfaces/      # Interface specs + stubs for deps
│   │   ├── src/
│   │   ├── tests/
│   │   │   ├── unit/
│   │   │   └── compliance/       # Interface compliance tests
│   │   └── CHANGELOG.md
│   │
│   ├── api/
│   │   ├── solo.yaml
│   │   ├── .solo/state.json
│   │   ├── .solo/spec/
│   │   ├── src/
│   │   └── tests/
│   │
│   └── web/
│       ├── solo.yaml
│       ├── .solo/state.json
│       ├── .solo/spec/
│       └── src/
│
├── integration/                  # Integration workspace
│   ├── solo.yaml
│   ├── .solo/state.json
│   ├── tests/
│   │   ├── integration/          # Cross-module contract tests
│   │   └── e2e/                  # End-to-end system tests
│   └── README.md
│
├── .claude/                      # Claude Code infrastructure
│   ├── workflows/                # Solo workflow scripts
│   │   ├── solo-init.js
│   │   ├── solo-research.js
│   │   ├── solo-plan.js
│   │   ├── solo-develop.js
│   │   ├── solo-integrate.js
│   │   ├── solo-review.js
│   │   └── solo-ship.js
│   ├── skills/                   # Skill files (incl. workspace-install)
│   ├── agents/                   # Subagents: product-owner, researcher, architect, developer
│   ├── commands/                 # Slash commands
│   │   └── solo/
│   │       ├── init.prompt.md
│   │       ├── discover.prompt.md
│   │       ├── brainstorm.prompt.md
│   │       ├── research.prompt.md
│   │       ├── prd.prompt.md
│   │       ├── plan.prompt.md
│   │       ├── develop.prompt.md
│   │       ├── integrate.prompt.md
│   │       ├── review.prompt.md
│   │       ├── ship.prompt.md
│   │       └── status.prompt.md
│   │                            # (spec/gate/template/tags CLIs live in the
│   │                            #  solo Python package, not a JS lib dir)
│
├── CHANGELOG.md
└── README.md
```

---

## Solo State Machine

Every `.solo/state.json` tracks the lifecycle of a project or module through deterministic phases:

```
IDEA → RESEARCH → ARCHITECT → DECOMPOSE → [per-module DEVELOP loop] → INTEGRATE → REVIEW → SHIP → MAINTAIN
```

### Phase Transitions

Each phase follows strict transition rules:

```
pending ──→ in_progress ──→ done ──→ approved
                │
                ├──→ blocked
                └──→ failed ──→ in_progress (retry)
```

Invalid transitions raise `ValidationError`. State is persisted to `.solo/state.json` for checkpoint/resume.

### State File Example

```json
{
  "version": 1,
  "project": "my-project",
  "phase": "develop",
  "timeline": [
    {"name": "init", "status": "done", "started_at": "2026-07-11T10:00:00Z", "completed_at": "2026-07-11T10:05:00Z", "note": "scaffolded"},
    {"name": "research", "status": "approved", "completed_at": "2026-07-11T12:00:00Z", "note": "research complete"},
    {"name": "architect", "status": "approved", "completed_at": "2026-07-11T14:00:00Z"},
    {"name": "decompose", "status": "approved", "completed_at": "2026-07-11T16:00:00Z"},
    {"name": "develop", "status": "in_progress"}
  ],
  "modules": {
    "core": {"status": "in_progress", "total_changes": 5, "shipped_changes": 3},
    "api": {"status": "blocked", "blocked_on": ["core"]}
  },
  "gates": {
    "brief": "approved",
    "roadmap": "approved"
  }
}
```

---

## Multi-Module Architecture

Solo's key innovation: **modules are developed in complete isolation behind interface contracts.**

```
my-project/                              # Parent orchestrator
├── solo.yaml                            # Top-level config
├── .solo/state.json                     # Parent state
│
├── modules/
│   ├── core/                            # Module A — isolated
│   │   ├── solo.yaml
│   │   ├── .solo/state.json
│   │   └── docs/interfaces/             # Interface specs + stubs for deps
│   │
│   └── api/                             # Module B — isolated
│       ├── solo.yaml
│       ├── .solo/state.json
│       └── docs/interfaces/
│
├── integration/                         # Integration workspace
│   ├── solo.yaml
│   ├── .solo/state.json
│   └── tests/
```

### Isolation Rules

1. Module A **never imports** Module B's code — it develops against a **stub** generated from B's interface spec
2. Stubs live in `modules/<name>/docs/interfaces/` and are auto-generated by `solo-stub`
3. Each module has its own `.solo/state.json` — independent checkpoint/resume
4. Each module runs its own pipeline — own `.solo/spec/`, own changes, own archive
5. `solo-status` at parent level aggregates all module states
6. `solo-integrate` replaces stubs with real implementations and validates contracts

### Integration Interface Format

```markdown
# Interface: core::search

## Provided by: core
## Consumed by: api
## Contract version: 1

## Data Types
### Record
- `id: str` — unique identifier
- `content: str` — document body
- `score: float` — relevance score

### SearchQuery
- `text: str` — search text
- `top_k: int` — max results

## Functions
### `search(query: SearchQuery) -> list[Record]`
- Execute a search against the core index
- Idempotent: yes
- Side-effects: none

### `ping() -> bool`
- Health check
- Returns True if core is ready

## Stub Specification
- `search()` returns 3 hardcoded Records
- `ping()` returns True
- No persistence — in-memory only
```

---

## Python CLI Tools Reference

### `solo-state` — State Manager

Manage `.solo/state.json` files with deterministic phase transitions.

```bash
solo-state read [path]                    # Read and validate state
solo-state write [path] --phase NAME      # Create/update state
solo-state enter [path] PHASE             # Enter a phase (in_progress)
solo-state complete [path] PHASE          # Complete a phase
solo-state gate-approve [path] GATE       # Record user gate approval
```

### `solo-scout` — Module Scanner

Discover `modules/*/solo.yaml` and return a dependency-ordered list.

```bash
solo-scout [project-root]                 # List all modules
# Output: [{name, path, toolchain, depends_on, provides, consumes}]
```

### `solo-deps` — Dependency Sorter

Topological sort of modules (Kahn's algorithm with cycle detection).

```bash
solo-deps [project-root]                  # Return module names in order
# Output: ["core", "api", "web"]
```

### `solo-status` — Status Aggregator

Read all `modules/*/.solo/state.json` and aggregate into a unified dashboard.

```bash
solo-status [project-root]                # Aggregate module states
# Output: {phase, modules[], overall_progress, blocked_modules, ...}
```

### `solo-stub` — Stub Generator

Parse an interface spec markdown file and generate a Python stub class for isolated development.

```bash
solo-stub <interface-spec.md>              # Print stub to stdout
solo-stub <interface-spec.md> --output <dir>  # Write stub to file
```

### `solo-audit` — Interface Auditor

Validate a module's actual source exports match its interface contract by parsing the AST.

```bash
solo-audit <module-dir> <interface-spec.md>
# Output: {ok, exports_found, exports_missing, issues}
# Exit code 1 on compliance failure
```

### `solo-count` — Change Counter

Count shipped vs pending changes in a module's `.solo/spec/changes/` tree.

```bash
solo-count [module-dir]                   # Count changes
# Output: {shipped, pending, total}
```

### `solo-spec` — Spec-Contract CLI

Native OpenSpec implementation. Operates on the `.solo/spec/` tree in the cwd.
(Formerly `node .claude/workflows/lib/solo-spec.js`.)

```bash
solo-spec init                            # Scaffold .solo/spec/ dirs
solo-spec new change <name>               # Create a change skeleton
solo-spec validate <change> [--strict]    # Validate a change's artifacts
solo-spec status --change <name>          # JSON status of one change
solo-spec list                            # {active, archived} changes
solo-spec archive <change>                # Move a change to archive/
```

### `solo-gate` — Gate Resolver

Map `git diff --name-only` output to the per-toolchain quality gates.
Config-optional: `solo.yaml` (pipeline section) → zero-config discovery → `resolve-gates` hook.
(Formerly `node .claude/workflows/lib/gate-resolver.js`.)

```bash
git diff --name-only <base>...HEAD | solo-gate --stdin --json
solo-gate packages/core/x.py apps/web/y.ts   # ad-hoc gate plan
```

### `solo-template` — Template Manager

Discover and manage optional task-planning templates under `.solo/spec/templates/`.
(Formerly `node .claude/workflows/lib/templates.js`.)

```bash
solo-template list [--json]               # List templates
solo-template show <name>                 # Print a template
printf '%s' "<body>" | solo-template create <name> --description "<d>"
solo-template remove <name>               # Delete a template
```

### `solo-tags` — Tag Resolver

Deterministic tag-driven skill/hook resolution.
(Formerly the dormant `lib/tag-resolver.js` module.)

```bash
solo-tags skills --tags a,b --dirs .claude/skills   # Skills matching tags
solo-tags hooks <event> --tags a,b --dirs <dirs>    # Hooks matching tags
solo-tags classify <files...> --mappings <cfg.json> # Infer tags from paths
```

---

## Claude Code Workflows (`.claude/workflows/solo-*.js`)

The workflow layer orchestrates agents through each lifecycle phase. Workflows use the `Workflow` tool's built-in primitives: `agent()`, `parallel()`, `pipeline()`, `phase()`, `log()`, and `workflow()`.

### Workflow Catalog

| Workflow | Phase | Orchestrates |
|---|---|---|
| `solo-init.js` | Init | Scaffold project, write config, create `.solo/state.json`, init git |
| `solo-research.js` | Research | `deep-research` skill → web search → synthesis → write `docs/research/` |
| `solo-plan.js` | Architect + Decompose | Synthesize brief → architecture → identify modules → write interface specs |
| `solo-develop.js` | Develop | Dispatch to module dirs, run per-module pipeline, aggregate state |
| `solo-integrate.js` | Integrate | Interface audit → stub replacement → contract tests → E2E tests |
| `solo-review.js` | Review | Security audit + docs audit + performance review |
| `solo-ship.js` | Ship | Changelog synthesis → version bump → release notes → tag |

### How a Workflow Uses the Python Tools

```javascript
// solo-develop.js (conceptual)
async function main() {
  phase('Discover modules')
  const modules = await agent(
    `Run "uv run solo-scout ." and parse the JSON output`,
    { label: 'discover-modules', schema: MODULE_LIST }
  )

  phase('Check state')
  const state = await agent(
    `Run "uv run solo-state .solo/state.json read" and parse the JSON`,
    { label: 'read-state', schema: STATE_SCHEMA }
  )

  phase('Develop modules')
  for (const mod of modules.filter(m => m.status !== 'done')) {
    // Dispatch to module directory using existing pipeline-driver
    await workflow('pipeline-driver', {
      change: 'all',
      base: 'main',
      workdir: `modules/${mod.name}`,
    })

    // Update module state
    await agent(
      `Run "uv run solo-state modules/${mod.name}/.solo/state.json write ..."`,
      { label: `update-${mod.name}-state` }
    )
  }

  phase('Aggregate status')
  await agent(
    `Run "uv run solo-status ." and report the results`,
    { label: 'aggregate-status' }
  )
}
```

---

## Skill System (`.claude/skills/`)

Solo leverages 22+ composable skills that provide domain knowledge to agents during each phase:

| Skill | Phase | Purpose |
|---|---|---|
| `spec-review-and-quality` | Spec review | 6-axis review: Structure, Clarity, Testability, Minimality, Consistency, Completeness |
| `code-review-and-quality` | Code review | 5-axis review: correctness, readability, architecture, security, performance |
| `test-driven-development` | Implementation | Red-Green-Refactor cycle, test-first discipline |
| `security-and-hardening` | Review | OWASP Top 10, multi-tenant isolation, input validation |
| `incremental-implementation` | Implementation | Thin vertical slices, one piece at a time |
| `git-workflow-and-versioning` | Ship | Conventional commits, trunk-based development, changelog |
| `debugging-and-error-recovery` | All | Systematic root-cause triage |
| `ci-cd-and-automation` | Verify | Polyglot CI/CD pipeline configuration |
| `documentation-and-adrs` | All | ADR lifecycle, decision recording |
| `spec-driven-development` | Spec | Spec-first development methodology |
| `planning-and-task-breakdown` | Plan | Task decomposition with acceptance criteria |
| `ui-design` | Design | UX-pattern-driven UI design, `ui.md` artifact |
| `solo-propose` | Propose | Scaffold OpenSpec changes |
| `solo-sync-specs` | Contract | Sync delta specs to canonical |

Skills are loaded by tag matching. A skill with no tags is universal (always loaded). Skills with tags (e.g., `[security]`, `[ui]`) are loaded only when the current work unit has matching tags.

---

## Slash Commands (`.claude/commands/solo/`)

Users interact with Solo through Claude Code slash commands. Each command is a `.prompt.md` file that invokes the corresponding workflow.

| Command | Action |
|---|---|
| `/solo:init --goal "build a..."` | Scaffold a new Solo project |
| `/solo:research` | Deep-research the domain |
| `/solo:plan` | Synthesize brief + architecture + module decomposition |
| `/solo:develop --all` | Develop all modules (dispatch to child pipelines) |
| `/solo:develop --module core` | Develop a single module |
| `/solo:integrate` | Integration phase: wire modules, run cross-module tests |
| `/solo:review` | Full system audit |
| `/solo:ship --bump minor` | Release |
| `/solo:status` | Show aggregate project status |
| `/solo:resume` | Resume from last checkpoint |

### Command Example (`.claude/commands/solo/develop.prompt.md`)

```markdown
---
tags: []
---
Consult these skills before acting:
- .claude/skills/incremental-implementation/SKILL.md
- .claude/skills/test-driven-development/SKILL.md
- .claude/skills/code-review-and-quality/SKILL.md

Run the `solo-develop` workflow with the user's args.

1. Read parent `.solo/state.json` via `solo-state read`
2. Discover and sort modules via `solo-scout` and `solo-deps`
3. For each module, dispatch `workflow('pipeline-driver', {workdir: 'modules/<name>'})`
4. Update module `.solo/state.json` via `solo-state write`
5. Report aggregate status via `solo-status`
```

---

## OpenSpec Contract System

Solo uses the OpenSpec system for spec-first development. Every change follows this lifecycle:

```
PROPOSAL → DESIGN → 6-AXIS SPEC REVIEW → REVISE → REPORT → CONTRACT → HANDOFF → IMPLEMENT (TDD) → CODE REVIEW → MERGE → ARCHIVE → PO-GATE
```

### Change Directory Structure

```
.solo/spec/changes/c0001-my-feature/
├── proposal.md           # What, Why, Depends on, Exit criterion
├── design.md             # Architecture decisions, data flow, module boundaries
├── tasks.md              # Numbered checklist tasks
├── specs/                # Delta specs (one per capability)
│   └── my-capability/spec.md  # REQ-N scenarios with Given/When/Then
├── review/
│   └── REVIEW.md         # 6-axis review verdict + findings
├── evidence/             # Test results, coverage, gates (post-ship)
└── ui.md                 # UI design (optional, user-facing changes only)
```

### Canonical Specs

After review approval, delta specs are synced to `.solo/spec/specs/<capability>/spec.md` — the published contract. All downstream modules depend on canonical specs, never on each other's code.

---

## Quality Gates

| Gate | Phase | Enforcer | Failure Action |
|---|---|---|---|
| Goal clarity | IDEA | Solo → user | Ask more questions |
| Research quality | RESEARCH | User review | User requests deeper research |
| Architecture viability | ARCHITECT | User review | User redirects |
| Interface completeness | DECOMPOSE | Solo validation | Auto-fix missing interfaces |
| Spec 6-axis review | DEVELOP | Parallel reviewers | Auto-revise (max 2 rounds) |
| TDD Red | DEVELOP | Test execution | Auto-fix (write test) |
| TDD Green | DEVELOP | Test execution | Auto-fix (write code) |
| Code review | DEVELOP | Parallel reviewers | Auto-fix (max 2 rounds) |
| Security review | DEVELOP | Security agents | Auto-fix or escalate |
| Suite gates | DEVELOP | Toolchain gates | Auto-fix (ruff/mypy/pytest) |
| Coverage | DEVELOP | Coverage tool | Warning if below threshold |
| PO acceptance | DEVELOP/PO | User review | Fix-forward loop (max 2 rounds) |
| Milestone exit | DEVELOP | User review | Hard-stop on failure |
| Integration tests | INTEGRATE | Test execution | Auto-fix or escalate |
| System audit | REVIEW | AI + user triage | Fix critical, defer minor |
| Regression | SHIP | CI suite | Block release |

---

## User-Agent Collaboration Model

Solo is designed for **collaborative autonomy**. The user is the Product Owner and Domain Expert; Solo is the Engineering Team.

| Phase | User Role | Automation Level |
|---|---|---|
| IDEA | Provide goal, answer questions | Solo asks clarifying questions |
| RESEARCH | Review findings, correct direction | Solo does full web research |
| ARCHITECT | Review architecture, make tradeoff decisions | Solo designs, presents options |
| DECOMPOSE | Validate module boundaries and interfaces | Solo decomposes, defines interfaces |
| DEVELOP | At PO gates: accept/reject/feedback | Fully autonomous |
| INTEGRATE | Verify end-to-end behavior | Solo writes/runs integration tests |
| REVIEW | Triage security/findings | Solo runs full audit |
| SHIP | Sign-off on release | Solo creates release artifacts |

---

## Configuration (`solo.yaml`)

```yaml
project:
  name: my-project
  version: 0.1.0
  description: "..."

goal: "Build a platform that..."

modules:
  - name: core
    description: "Core data types and interfaces"
    toolchain: py
    depends_on: []
    interfaces:
      provides: ["core::search", "core::storage"]
      consumes: []
  - name: api
    description: "REST API server"
    toolchain: py
    depends_on: [core]
    interfaces:
      provides: ["api::endpoints"]
      consumes: ["core::search"]

milestones:
  - name: M0-foundation
    exit-gate: "CLI can run"
    depends-on: []
  - name: M1-core
    exit-gate: "Core API passes all scenarios"
    depends-on: [M0-foundation]

quality:
  min-coverage: 90
  type-check: strict
  lint: ruff

collaboration:
  review_gates:
    brief: approve
    roadmap: review
    ship: approve
```

---

## Development

```bash
# Clone
git clone https://github.com/minhlucvan/solo.git
cd solo

# Install
uv sync

# Run tests
uv run pytest

# Run a specific tool
uv run solo-state --help
uv run solo-scout --help

# Lint
uv run ruff check solo/
uv run mypy solo/
```

---

## Provenance

Solo's pipeline-driver workflow, OpenSpec contract system, 6-axis spec review, gate resolver, and multi-module decomposition were proven on production code — autonomously shipping 24+ real changes across M0 through M2 milestones — before being generalized into this standalone framework.

---

## License

MIT
