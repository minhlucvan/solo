---
tags: []
---
# /solo:implement — Implement an approved change (TDD) and open the code PR

Consult these skills before acting:
- .claude/skills/test-driven-development/SKILL.md
- .claude/skills/incremental-implementation/SKILL.md
- .claude/skills/code-review-and-quality/SKILL.md
- .claude/skills/security-and-hardening/SKILL.md

## Instructions

Precondition: the spec PR from `/solo:spec-pr` is merged (the contract is on base).

Run the `ship-code` workflow:

`workflow('ship-code', { change: '<change>', base: 'main' })`

Per unit: Red → Green → one commit. Then Verify (resolver-selected per-toolchain
gates via `solo-gate` + `solo-spec validate`), Review (code-review + security),
Evidence, Sync RECONCILE, CHANGELOG, and open/update the code PR. Pass
`--local` for the local merge+archive path, `--worktree` for isolation. Report
the PR URL and the agent review findings.
