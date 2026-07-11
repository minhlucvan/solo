---
tags: []
---
# /solo:template — Manage task-planning templates

Consult these skills before acting:
- .claude/skills/planning-and-task-breakdown/SKILL.md

## Instructions

Manage the optional, skill-like planning templates under `.solo/spec/templates/`
via the `solo-template` CLI (or the `template` workflow for authored guides):

- `/solo:template-list`   → `solo-template list`
- `/solo:template-show <name>` → `solo-template show <name>`
- `/solo:template-create <name> --description "<d>"` → `workflow('template', { action: 'create', name, prompt })`
- `/solo:template-update <name>` → `workflow('template', { action: 'update', name, prompt })`
- `/solo:template-remove <name>` → `solo-template remove <name>`

Report the resulting template path or catalog.
