---
tags: []
---
# /solo:init — Scaffold a new Solo project

Consult these skills before acting:
- .claude/skills/incremental-implementation/SKILL.md
- .claude/skills/test-driven-development/SKILL.md
- .claude/skills/documentation-and-adrs/SKILL.md

## Instructions

1. Ask the user for their project goal if not provided in args.

2. Create the project structure:
   - `solo.yaml` with the user's project name
   - `.solo/state.json` — call `solo-state write --phase init --status done`
   - `docs/idea.md` — capture the goal
   - The **standardized `docs/` tree** — `docs/product/`, `docs/research/`,
     `docs/engineering/` (with `interfaces/` and `decisions/` subdirs), and a
     `docs/README.md` describing the layout (copy the canonical map from the
     framework's `docs/README.md`). See the `project-discovery` skill.
   - `modules/` — directory for future module sub-projects

3. **Scaffold the project operating manual** — copy `.claude/templates/CLAUDE.md`
   to the project root as `CLAUDE.md` and substitute:
   - `{{PROJECT_NAME}}` → the project name
   - `{{PROJECT_GOAL}}` → the one-line goal
   Leave the `<...>` Project Specifics placeholders for `/solo:plan` to fill once
   the toolchain and run/test commands are known. This manual is what makes every
   downstream phase autonomous, TDD-driven, and product-focused — do not skip it.

4. Initialize git: `git init`

5. Report what was created (including `CLAUDE.md`) and suggest next steps:
   `/solo:research` or `/solo:plan`.
