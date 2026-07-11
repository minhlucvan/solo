---
tags: []
---
# /solo:plan — Synthesize brief, architecture, and module decomposition

Consult these skills before acting:
- .claude/skills/planning-and-task-breakdown/SKILL.md
- .claude/skills/spec-driven-development/SKILL.md
- .claude/skills/documentation-and-adrs/SKILL.md

## Instructions

### Phase 1: Brief

1. Read `docs/research/` and `docs/idea.md`.
2. Synthesize `.solo/spec/PROJECT_BRIEF.md` with:
   - Mission statement, non-negotiables, product perspective
   - Milestones and exit gates
   - Definition of done, out of scope
3. Auto-review the brief, revise until clean, then present to user.
4. User must approve before proceeding. Call `solo-state gate-approve .solo/state.json brief`.

### Phase 2: Architecture

1. Design system architecture: C4 diagrams, data flow, tech stack.
2. Write `docs/architecture.md`.
3. **Fill in `CLAUDE.md` Project Specifics** — now that the toolchain and
   commands are decided, replace the `<...>` placeholders in the project root
   `CLAUDE.md` (Project Specifics section) with the real setup, test, lint/
   typecheck, and run-the-app commands. Keep them in sync with `solo.yaml`. This
   keeps the autonomous operating manual accurate for every later phase.
4. Present to user for approval. Call `solo-state complete .solo/state.json architect --status approved`.

### Phase 3: Module Decomposition

1. Identify module boundaries (domain, deployment, parallelization).
2. For each module, write an interface spec at `docs/interfaces/<provider>--<consumer>.md`.
3. Write `docs/modules.md` — module catalog with dependency graph.
4. Write `.solo/spec/ROADMAP.md` — milestone → capability → module mapping.
5. Scaffold `modules/<name>/` directories with their own `solo.yaml`:
   ```
   modules/<name>/
   ├── solo.yaml           # name, toolchain, depends_on, interfaces
   ├── .solo/state.json    # initialized by solo-state write
   ├── .solo/spec/
   ├── src/
   ├── tests/
   └── docs/interfaces/    # stubs for dependent modules
   ```
6. Present module decomposition to user for approval.
7. On approval, call `solo-state complete .solo/state.json decompose --status approved`.
