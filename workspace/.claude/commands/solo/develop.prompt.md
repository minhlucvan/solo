---
tags: []
---
# /solo:develop — Develop one or all modules

Consult these skills before acting:
- .claude/skills/incremental-implementation/SKILL.md
- .claude/skills/test-driven-development/SKILL.md
- .claude/skills/code-review-and-quality/SKILL.md
- .claude/skills/security-and-hardening/SKILL.md

## Instructions

1. Read parent `.solo/state.json` — verify DECOMPOSE is approved.

2. Run `solo-state enter .solo/state.json develop` to mark phase in progress.

3. Discover modules: run `solo-scout .` to get the module list.

4. Sort by dependency: run `solo-deps .` to get topological order.

5. If `--module <name>` was specified, develop only that module.
   If `--all` or no module specified, develop all modules in dependency order.

6. For each module:
   a. `cd modules/<name>`
   b. Call `solo-state write modules/<name>/.solo/state.json --phase develop --status in_progress`
   c. Run the full change pipeline by calling `workflow('pipeline-driver', { base: 'main', mode: 'full' })` in the module's directory.
   d. Call `solo-state complete modules/<name>/.solo/state.json develop --status done` on completion.

7. Run `solo-status .` to show aggregate progress.

8. Report results to user.

## Parallel Execution

For modules at the same dependency level (no inter-dependency), run them in parallel using `parallel()` with worktree isolation.
