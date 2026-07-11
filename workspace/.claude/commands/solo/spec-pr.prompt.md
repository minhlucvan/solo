---
tags: []
---
# /solo:spec-pr — Open the SPEC PR (contract-only)

Consult these skills before acting:
- .claude/skills/solo-sync-specs/SKILL.md
- .claude/skills/spec-review-and-quality/SKILL.md

## Instructions

Preconditions: the change's `review/REVIEW.md` verdict is APPROVE and
`solo-spec validate "<change>" --strict` passes.

Run the `spec-pr` workflow:

`workflow('spec-pr', { change: '<change>', base: 'main' })`

It syncs the change's delta specs into canonical `.solo/spec/specs/`, branches
`spec/<change>`, commits ONLY the spec artifacts + synced canonical specs, and
opens a code-free spec PR (no auto-merge). Report the PR URL.
