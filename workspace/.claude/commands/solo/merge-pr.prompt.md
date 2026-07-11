---
tags: []
---
# /solo:merge-pr — Merge the SPEC or CODE PR for a change

Consult these skills before acting:
- .claude/skills/git-workflow-and-versioning/SKILL.md

## Instructions

Run the `merge-pr` dispatcher, which auto-detects whether the branch is
`spec/<change>` or `feat/<change>` and delegates accordingly:

`workflow('merge-pr', { change: '<change>', base: 'main' })`

- spec PR → updates title/body, merges, fires the after-spec-pr-merged lifecycle.
- code PR → preflight (incl. changelog), archive on branch, merge, close linked
  issues, fire the after-code-pr-merged lifecycle.
