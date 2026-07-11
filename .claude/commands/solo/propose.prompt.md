---
tags: []
---
# /solo:propose — Scaffold a new OpenSpec change

Consult these skills before acting:
- .claude/skills/solo-propose/SKILL.md
- .claude/skills/spec-driven-development/SKILL.md

## Instructions

Run the `propose` workflow with the user's free-text request as args:

`workflow('propose', { prompt: '<user request>', base: 'main' })`

It scaffolds `.solo/spec/changes/<change>/` (proposal.md, design.md, tasks.md,
delta specs, and ui.md when the change has a user-facing surface). With
`--worktree`, it creates a persistent `spec/<change>` worktree so the main
checkout stays on the base branch.

Report the created change slug and artifact paths to the user.
