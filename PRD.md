# Solo — Autonomous Software Company in a Claude

## Product Requirements Document v1.0

> **Status**: Active Development | **Version**: 0.1.0 | **Last Updated**: 2026-07-11

---

## 1. Executive Summary

Solo is a complete infrastructure for autonomous, goal-driven software development. It transforms a product idea into production-ready software by orchestrating Claude Code agents through the full SDLC — research, architecture, module decomposition, per-module implementation, integration, review, and shipping.

Solo is designed around one core insight: **the most efficient software development is parallel development behind interface contracts.** Each module is developed in complete isolation against a shared interface specification, then wired together in a dedicated integration phase. This mirrors how successful software companies scale — multiple teams working independently against shared APIs.

Solo does not replace the developer. Instead, it amplifies them. The user is the Product Owner and Domain Expert (deciding WHAT and WHY). Solo is the Engineering Team (deciding HOW and executing). The user reviews key artifacts at natural boundaries; they never need to write code, specs, or tests.

### What Solo Is

- A **state machine** for software development — deterministic phases with checkpoint/resume
- A **multi-module orchestration engine** — parallel development behind interface contracts
- A **Claude Code workflow framework** — agent orchestration scripts for each lifecycle phase
- A **Python toolchain** — deterministic CLI tools for state tracking, stub generation, interface auditing
- A **skill integration layer** — 22+ composable skills that guide agents through each phase
- An **OpenSpec contract system** — spec-first development with 6-axis quality review

### What Solo Is Not

- Not a standalone CLI tool — everything runs through Claude Code's existing workflow system
- Not a CI/CD platform — Solo drives development, not deployment (though it handles release)
- Not a project management tool — status tracking is for agent orchestration, not human dashboards
- Not a replacement for human judgment — the user remains the domain expert and final decision-maker

---

## 2. Problem Statement

### 2.1 The Challenge

Building production-ready software requires orchestrating many activities:

1. **Researching** the domain, competitors, and technology landscape
2. **Architecting** the system — making design decisions with tradeoffs
3. **Decomposing** into modules that can be developed independently
4. **Specifying** each module's behavior with testable scenarios
5. **Implementing** each module — writing code, tests, and documentation
6. **Integrating** modules together and validating interfaces
7. **Reviewing** for security, performance, and correctness
8. **Shipping** — versioning, changelogs, releases

Each activity requires different expertise, different tools, and different quality gates. The cognitive load of context-switching between them is immense. Solo eliminates this by having specialized agents handle each phase, with the user providing direction at key decision points.

### 2.2 Why Existing Approaches Fall Short

| Approach | Limitation |
|---|---|
| Traditional SDLC | Slow, document-heavy, human-bottlenecked at every phase |
| AI code generation (Cursor, Copilot) | No lifecycle management — generates code snippets without context |
| AI agents (single-shot) | No state, no resume, no multi-phase orchestration |
| Monolithic AI pipelines | One context window can't hold the full system — detail is lost |
| Manual microservice decomposition | Massive coordination overhead, interface drift |

### 2.3 Solo's Solution

Solo solves these problems through:

1. **Hierarchical orchestration** — parent project dispatches to child modules, each with its own state and pipeline. No single context window holds the entire system.
2. **Interface contracts** — modules develop against shared specs, never against each other's code. This eliminates coordination overhead and interface drift.
3. **Deterministic state machine** — every phase transition is validated. Checkpoint/resume means work is never lost.
4. **Composable skills** — agents load domain knowledge per-phase, keeping prompts focused and effective.
5. **Quality gates at every boundary** — spec review, code review, security review, PO acceptance — each with auto-fix loops before human escalation.

---

## 3. Target Audience

| Persona | Role | How They Use Solo |
|---|---|---|
| **Indie developer** | Product Owner + solo engineer | Defines the vision, reviews key artifacts, Solo does the rest |
| **Technical founder** | Domain expert + decision-maker | Provides domain knowledge, makes architecture tradeoffs, approves releases |
| **Small team lead** | Architect + reviewer | Decomposes the system into modules, reviews specs and code |
| **Open source maintainer** | Maintainer | Uses Solo to automate feature development while reviewing contributions |
| **Agency/consultancy** | Client-facing lead | Rapidly prototypes and ships MVPs for clients with minimal overhead |

---

## 4. Architecture

### 4.1 Layers

Solo has four layers, each building on the one below:

```
┌─────────────────────────────────────────────────┐
│  Layer 4: Slash Commands                         │
│  /solo:init /solo:research /solo:develop ...     │
│  User-facing interface into the system            │
├─────────────────────────────────────────────────┤
│  Layer 3: Claude Code Workflows (.js)            │
│  solo-init / solo-research / solo-plan / ...      │
│  Agent orchestration using agent()/parallel()     │
├─────────────────────────────────────────────────┤
│  Layer 2: Python Tooling (solo-state, etc.)       │
│  Deterministic logic: state machine, stubs, audit │
├─────────────────────────────────────────────────┤
│  Layer 1: Claude Code Primitives                  │
│  Workflow tool, agent(), skills, gates, OpenSpec  │
└─────────────────────────────────────────────────┘
```

### 4.2 State Machine

The Solo state machine has 9 phases with deterministic transitions:

```
                    ┌──────────────────┐
                    │      IDEA        │  User provides goal
                    └────────┬─────────┘
                             │
                    ┌────────▼─────────┐
              ┌─────│    RESEARCH      │─────┐
              │     └────────┬─────────┘     │
              │              │               │
              │     ┌────────▼─────────┐     │
              │     │   ARCHITECT      │     │  User approves
              │     └────────┬─────────┘     │
              │              │               │
              │     ┌────────▼─────────┐     │
              │     │   DECOMPOSE      │     │  User approves
              │     └────────┬─────────┘     │
              │              │               │
              │     ┌────────▼─────────┐     │
              │     │    DEVELOP       │     │  Per-module loop
              │     │  (per module)    │     │  (parallel)
              │     └────────┬─────────┘     │
              │              │               │
              │     ┌────────▼─────────┐     │
              │     │   INTEGRATE      │◄────┘  All modules shipped
              │     └────────┬─────────┘
              │              │
              │     ┌────────▼─────────┐
              │     │    REVIEW        │
              │     └────────┬─────────┘
              │              │
              │     ┌────────▼─────────┐
              │     │     SHIP         │
              │     └────────┬─────────┘
              │              │
              │     ┌────────▼─────────┐
              └─────│    MAINTAIN      │  Bug fixes, feature requests
                    └──────────────────┘
```

Each phase has four possible statuses with strict transition rules:

```
pending ──→ in_progress ──→ done ──→ approved
                │
                ├──→ blocked
                └──→ failed ──→ in_progress (retry)
```

### 4.3 Multi-Module Engine

The multi-module engine is Solo's key architectural innovation. It enables **N modules to be developed simultaneously** without coordination overhead.

**How it works:**

1. **DECOMPOSE** identifies modules and writes interface contracts to `docs/interfaces/`
2. **Each module** gets its own directory under `modules/<name>/` with:
   - Its own `.solo/state.json` (independent lifecycle)
   - Its own `.solo/spec/` tree (independent specs and changes)
   - Its own `docs/interfaces/` (stubs for dependent modules)
3. **Modules develop in parallel** — `solo-develop.js` dispatches to each module directory
4. **No cross-module code references** — modules import only stubs, never each other's code
5. **INTEGRATE** replaces stubs with real implementations and validates all contracts

**Dependency resolution:**
- Parent workflow runs `solo-deps` to get topological order
- Independent modules (no deps) run in parallel via `agent()` → `parallel()`
- Dependent modules wait for upstream modules to ship their interfaces
- `solo-status` shows blocked modules and their dependencies

### 4.4 OpenSpec Contract System

Every change follows a strict lifecycle:

```
PROPOSAL
  │  proposal.md: What, Why, Depends on, Exit criterion
  ▼
DESIGN
  │  design.md: Architecture decisions, data flow
  ▼
6-AXIS SPEC REVIEW (parallel)
  │  Structure │ Clarity │ Testability │ Minimality │ Consistency │ Completeness
  ▼
REVISE (auto-fix loop, max 2 rounds)
  │
  ▼
REPORT → REVIEW.md verdict: APPROVE or REVISE
  │
  ▼
CONTRACT → delta specs synced to canonical .solo/spec/specs/
  │
  ▼
HANDOFF → .handoff/ with test-first work units
  │
  ▼
IMPLEMENT (TDD: Red→Green→Commit per unit)
  │
  ▼
CODE REVIEW (parallel reviewers + security)
  │
  ▼
MERGE → main
  │
  ▼
ARCHIVE → .solo/spec/changes/archive/ with evidence bundle
  │
  ▼
PO-GATE → user accepts or sends feedback
```

---

## 5. Skills System

Solo leverages 22+ composable skills that provide domain knowledge to agents. Skills are markdown files in `.claude/skills/<name>/SKILL.md` with optional tag-based loading.

### 5.1 Skill Categories

| Category | Skills |
|---|---|
| **Specification** | spec-driven-development, spec-review-and-quality, solo-propose, solo-sync-specs |
| **Implementation** | test-driven-development, incremental-implementation, code-simplification |
| **Quality** | code-review-and-quality, security-and-hardening, debugging-and-error-recovery, debug-and-fix |
| **Process** | git-workflow-and-versioning, documentation-and-adrs, ci-cd-and-automation, planning-and-task-breakdown |
| **Design** | ui-design, ux-pattern-audit, visual-concept |
| **Meta** | orchestrator, using-agent-skills, tag-system |
| **Template** | converge-planning |

### 5.2 Tag-Based Loading

Skills are loaded based on tag matching:

- **No tags** = universal (always loaded for every agent)
- **With tags** = loaded only when work unit has matching tags (AND logic)
- **Multiple matches** = all matching skills are loaded (union)

Example tag-skill mapping:
- `[security]` → security-and-hardening
- `[ui]` → ui-design, ux-pattern-audit
- `[infra]` → git-workflow-and-versioning, ci-cd-and-automation
- `[test]` → test-driven-development
- `[docs]` → documentation-and-adrs

---

## 6. User-Agent Collaboration

Solo is designed for **collaborative autonomy**. The user and Solo have clearly defined roles:

### Decision Gates

| Decision | Who Decides | When |
|---|---|---|
| What to build | **User** | Start of project (IDEA) |
| Research direction | **User** reviews | After RESEARCH phase |
| Architecture tradeoffs | **User** approves | After ARCHITECT phase |
| Module boundaries | **User** approves | After DECOMPOSE phase |
| Spec correctness | **Solo** (auto-review) | During DEVELOP (per change) |
| Implementation details | **Solo** | During DEVELOP |
| Code quality | **Solo** (auto-review) | During DEVELOP |
| Security posture | **Solo** → escalates to user | During REVIEW |
| Release timing | **User** | During SHIP |

### Feedback Loop

When the user provides feedback:
1. Solo records the feedback in `.solo/state.json` gates
2. If "approve" → transition to next phase
3. If "revise with comments" → re-enter auto-revise loop with user comments as constraints
4. If "reject" → stop with summary of what needs to change

---

## 7. Quality Gates

### 7.1 Gate Catalog

| Gate | Phase | Enforcer | Max Auto-Fix | Escalation |
|---|---|---|---|---|
| Goal clarity | IDEA | Solo → user | — | User must clarify |
| Research verifiability | RESEARCH | Adversarial verification | 1 re-run | User corrects direction |
| Brief quality | ARCHITECT | AI reviewer | 3 revisions | User revises |
| Roadmap coverage | DECOMPOSE | AI reviewer | — | User adds missing items |
| Spec validity | DEVELOP | `solo-spec validate --strict` | Fix structural | Escalate |
| 6-axis spec review | DEVELOP | Parallel AI critics | 2 revisions | Escalate on stall |
| Test-first discipline | DEVELOP | Handoff validation | — | Block |
| Red-Green | DEVELOP | Test execution | 3 attempts | Rewrite strategy |
| Per-toolchain gates | DEVELOP | Gate resolver | 3 repairs | Escalate |
| Code review | DEVELOP | Parallel reviewers | 3 revisions | Rewrite strategy |
| Regression | DEVELOP | Test suite | — | Block release |
| PO acceptance | DEVELOP | User | 3 fix-forward loops | Stop |
| Integration tests | INTEGRATE | Test execution | 3 attempts | Escalate on design mismatch |
| Security audit | REVIEW | Security agents | Auto-fix low/med | Escalate high/critical |
| Ship approval | SHIP | User | — | Go/no-go |

### 7.2 Failure Escalation

When Solo can't auto-resolve an issue:

1. **Log context** → `.solo/escalations/<timestamp>.json`
2. **Present options** to user: fix hint, skip, manual fix, abort
3. **User responds** with guidance
4. **Solo resumes** with user's input as additional constraints

---

## 8. Implementation Status

### Phase 1: Python Tooling ✅ (Complete)

| Tool | Status | Description |
|---|---|---|
| `solo/state.py` | ✅ | SoloState machine with JSON persistence and transition validation |
| `solo/discover.py` | ✅ | Module scanner with YAML config loading |
| `solo/deps.py` | ✅ | Topological sort with cycle detection |
| `solo/status.py` | ✅ | Multi-module status aggregation |
| `solo/stubgen.py` | ✅ | Interface spec parser + Python stub generator |
| `solo/audit.py` | ✅ | AST-based interface compliance auditor |
| `solo/cli.py` | ✅ | 7 Typer CLI entry points |
| `tests/` | ✅ | 17 passing tests |

### Phase 2: Solo Workflows 🔄 (Next)

| Workflow | Status | Description |
|---|---|---|
| `solo-init.js` | ⏳ | Scaffold project, write config |
| `solo-research.js` | ⏳ | Deep-research domain |
| `solo-plan.js` | ⏳ | Brief → architecture → decompose |
| `solo-develop.js` | ⏳ | Multi-module dispatch orchestrator |
| `solo-integrate.js` | ⏳ | Integration tests, interface audit |
| `solo-review.js` | ⏳ | Security/docs/performance audit |
| `solo-ship.js` | ⏳ | Release automation |

### Phase 3: Slash Commands ⏳ (Planned)

| Command | Status | Description |
|---|---|---|
| `/solo:init` | ⏳ | Scaffold project |
| `/solo:research` | ⏳ | Run research |
| `/solo:plan` | ⏳ | Plan + decompose |
| `/solo:develop` | ⏳ | Develop modules |
| `/solo:integrate` | ⏳ | Integration |
| `/solo:review` | ⏳ | Full audit |
| `/solo:ship` | ⏳ | Release |
| `/solo:status` | ⏳ | Dashboard |
| `/solo:resume` | ⏳ | Resume |

---

## 9. Success Criteria

1. A user can type `/solo:init --goal "build a..."` and get a fully scaffolded project with `.solo/` state
2. `/solo:research` produces a research-backed PRD with competitive analysis and technology assessment
3. `/solo:plan` produces an approved architecture with clear module boundaries and interface specs
4. Each module develops independently — zero cross-module code imports, stubs only
5. `solo-status` correctly aggregates all module states into a unified dashboard
6. Integration phase detects contract violations before they reach production
7. Entire flow from idea to shipped product requires < 10 user decisions
8. A 3-module project ships in under 24 hours wall-clock

---

## 10. Appendix

### A. Interface Spec Format

```markdown
# Interface: <provider>::<name>

## Provided by: <module-name>
## Consumed by: <module-name>
## Contract version: <integer>

## Data Types
### <TypeName>
- `<field>: <type>` — description

## Functions
### `<func_name>(<params>) -> <return_type>`
- Description
- Idempotent: yes/no
- Side-effects: description

## Stub Specification
- Stub behavior description
```

### B. `.solo/state.json` Schema

```json
{
  "version": 1,
  "project": "string",
  "phase": "string (PhaseName)",
  "subphase": "string",
  "timeline": [
    {"name": "string", "status": "PhaseStatus", "started_at": "ISO8601|null",
     "completed_at": "ISO8601|null", "note": "string|null"}
  ],
  "modules": {
    "name": {"status": "PhaseStatus", "total_changes": 0, "shipped_changes": 0,
             "active_change": "string|null", "active_phase": "string|null",
             "blocked_on": ["string"]}
  },
  "gates": {"name": "approved"},
  "budget_total": "int|null",
  "budget_used": 0,
  "git_head": "string|null",
  "notes": "string|null"
}
```

### C. `solo.yaml` Schema

```yaml
project:
  name: string
  version: semver
  description: string
goal: string
modules:
  - name: string
    description: string
    toolchain: py|go|ts
    depends_on: [string]
    interfaces:
      provides: [string]
      consumes: [string]
milestones:
  - name: string
    exit-gate: string
    depends-on: [string]
quality:
  min-coverage: int
  type-check: strict|normal|off
  lint: ruff|golangci-lint|eslint|off
collaboration:
  review_gates:
    brief: approve|review|skip
    roadmap: approve|review|skip
    ship: approve|review|skip
```

---

## 11. Glossary

| Term | Definition |
|---|---|
| **Solo** | The autonomous SDLC framework |
| **Module** | An isolated sub-project with its own `.solo/` state and `.solo/spec/` tree |
| **Interface contract** | A markdown spec defining what a module provides and consumes |
| **Stub** | A lightweight fake of a module, auto-generated from its interface spec |
| **OpenSpec** | A spec-first development system with 6-axis review |
| **Skill** | Domain knowledge injected into agent prompts |
| **Gate** | A quality checkpoint that must pass before proceeding |
| **PO gate** | Product Owner acceptance gate — user reviews delivered evidence |
| **Phase** | A stage in the Solo lifecycle (research, architect, develop, etc.) |
| **State file** | `.solo/state.json` — persists lifecycle state for checkpoint/resume |
| **Workflow** | A `.js` script running on Claude Code's Workflow tool |
| **Canonical spec** | The merged, authoritative spec in `.solo/spec/specs/` |
