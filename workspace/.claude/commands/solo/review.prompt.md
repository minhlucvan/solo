---
tags: []
---
# /solo:review — Full system audit

Consult these skills before acting:
- .claude/skills/code-review-and-quality/SKILL.md
- .claude/skills/security-and-hardening/SKILL.md
- .claude/skills/documentation-and-adrs/SKILL.md

## Instructions

1. Run `solo-state enter .solo/state.json review`.

2. Security review: Run the `security-and-hardening` skill across the full codebase:
   - Input validation on all API boundaries
   - Secret/credential handling
   - Dependency vulnerability scan
   - OWASP Top 10 mapping
   - Write `docs/audit/security-review.md`

3. Documentation audit:
   - README.md complete?
   - API docs generated?
   - Architecture docs up-to-date?
   - CHANGELOG.md current?
   - ADRs recorded for key decisions?
   - Write `docs/audit/documentation-audit.md`

4. Performance review:
   - N+1 queries?
   - Unbounded loops?
   - Resource cleanup?
   - Write `docs/audit/performance-review.md`

5. Present all findings with severity ratings to the user for triage.

6. On user approval, call `solo-state complete .solo/state.json review --status approved`.
