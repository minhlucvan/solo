---
tags: []
---
# /solo:init — Install a new Solo workspace (product project)

Consult these skills before acting:
- .claude/skills/workspace-install/SKILL.md
- .claude/skills/incremental-implementation/SKILL.md
- .claude/skills/test-driven-development/SKILL.md
- .claude/skills/documentation-and-adrs/SKILL.md

Init is an **installation**: it scaffolds a self-contained **workspace** (the
product) from the `workspace/` template and installs the Solo tooling into it.
This keeps the two development angles separate — the Solo *framework* (this repo)
vs the *workspace* product you're about to build.

## Instructions

1. Ask the user for the project **name** and one-line **goal** if not in args.
   Decide the **target** directory (default: current dir if empty, else a new
   `./<name>/` subdir; never clobber existing product files).

2. Run the **`workspace-install`** skill to:
   - Copy the whole `workspace/` template → target in one step — `CLAUDE.md`,
     `solo.yaml`, `README.md`, `.gitignore`, the standardized `docs/` tree,
     `modules/`, `integration/`, **and the bundled `.claude/` tooling** (commands,
     skills, agents, workflows, hooks). No separate tooling-fetch step.
   - Substitute `{{PROJECT_NAME}}` and `{{PROJECT_GOAL}}` in the copied product
     files (leave the `<...>` Project Specifics in `CLAUDE.md` for `/solo:plan`).
   - Initialize state (`solo-state write .solo/state.json --phase init --status done`)
     and `git init`.

3. Capture the goal in `docs/idea.md` (already templated — ensure it reads well).

4. Verify: no leftover `{{...}}` tokens, the `docs/` tree and `.claude/` tooling
   are present.

5. Report what was installed (including `CLAUDE.md` and the `.claude/` tooling) and
   suggest next steps: `/solo:discover` (greenfield or brownfield) or `/solo:plan`.

> **Re-install / upgrade:** running `/solo:init` in an existing workspace only
> refreshes the `.claude/` tooling to the current framework version — product code
> and docs are untouched.
