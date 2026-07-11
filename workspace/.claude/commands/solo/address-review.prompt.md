---
tags: []
---
# /solo:address-review — Address human review feedback on the code PR

Consult these skills before acting:
- .claude/skills/code-review-and-quality/SKILL.md
- .claude/skills/debug-and-fix/SKILL.md

## Instructions

Run the `address-review` workflow for the change's open code PR:

`workflow('address-review', { change: '<change>', base: 'main' })`

For each actionable review comment: edit on the branch, re-run the
resolver-selected gates (`solo-gate`) on the touched files, make a focused
commit. Push, reply to / resolve each thread, then STOP for human re-review.
Never merges. Honors `dryRun`.
