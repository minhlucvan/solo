---
tags: []
---
# /solo:spec — Author + quality-assure a change spec (6-axis review)

Consult these skills before acting:
- .claude/skills/spec-review-and-quality/SKILL.md
- .claude/skills/spec-driven-development/SKILL.md

## Instructions

Run the `spec-change` workflow for the target change:

`workflow('spec-change', { change: '<change>', base: 'main' })`

It drafts the spec if missing, runs the 6-axis review (Structure, Clarity,
Testability, Minimality, Consistency, Completeness), auto-revises, and writes
`review/REVIEW.md` with the verdict. Report APPROVE/REVISE and any findings.
