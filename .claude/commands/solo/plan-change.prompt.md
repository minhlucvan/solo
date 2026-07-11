---
tags: []
---
# /solo:plan-change — Plan a change into test-first work units

Consult these skills before acting:
- .claude/skills/planning-and-task-breakdown/SKILL.md
- .claude/skills/incremental-implementation/SKILL.md

## Instructions

Run the `ship-plan` workflow for an approved change:

`workflow('ship-plan', { change: '<change>', base: 'main' })`

It groups the change into a few TDD, single-toolchain work units under
`.handoff/<change>/` (plan.json + one tasks file per unit). Writes NO production
code and creates NO branch. The handoff is meant to be reviewed before
`/solo:implement` executes it.
