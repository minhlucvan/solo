---
tags: []
---
# /solo:init — Scaffold a new Solo project

Consult these skills before acting:
- .claude/skills/incremental-implementation/SKILL.md
- .claude/skills/documentation-and-adrs/SKILL.md

## Instructions

1. Ask the user for their project goal if not provided in args.

2. Create the project structure:
   - `solo.yaml` with the user's project name
   - `.solo/state.json` — call `solo-state write --phase init --status done`
   - `docs/idea.md` — capture the goal
   - `docs/interfaces/` — directory for future interface specs
   - `modules/` — directory for future module sub-projects

3. Initialize git: `git init`

4. Report what was created and suggest next steps: `/solo:research` or `/solo:plan`
