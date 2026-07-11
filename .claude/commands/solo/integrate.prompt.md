---
tags: []
---
# /solo:integrate — Integration phase: wire modules together

Consult these skills before acting:
- .claude/skills/incremental-implementation/SKILL.md
- .claude/skills/test-driven-development/SKILL.md
- .claude/skills/code-review-and-quality/SKILL.md

## Instructions

1. Run `solo-state enter .solo/state.json integrate`.

2. Interface audit: For each module → interface spec pair, run `solo-audit modules/<name> docs/interfaces/<spec>.md`.
   All must pass before proceeding.

3. Stub replacement: For each consumer module, replace stubs in `modules/<consumer>/docs/interfaces/` with real implementations from provider modules (via relative imports).

4. Integration tests: Write contract tests in `integration/tests/` for each interface edge:
   - Contract test: real provider + real consumer
   - Round-trip test: data flows end-to-end
   - Failure test: module unavailable → graceful degradation

5. E2E smoke test: Full system scenario touching all modules.

6. Run all tests. Fix issues found (auto-fix within bounds, escalate on design mismatches).

7. Write `docs/integration-report.md` with results.

8. Present to user for approval. On approval, call `solo-state complete .solo/state.json integrate --status approved`.
