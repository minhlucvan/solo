# Debug Report

**Issue:** [Short description]
**Date:** [YYYY-MM-DD]
**Status:** `Open` → `Investigating` → `Fixed` → `Verified`

---

## Environment

| Field | Value |
|-------|-------|
| Branch | |
| OS | |
| Browser (FE) | |
| Node / Python / Go version | |
| Relevant toolchain | |

## Symptom

<!-- What happens? Include screenshots, error messages, or logs. -->

> _Paste error output or describe what you see here._

## Expected behavior

<!-- What should happen instead? -->

## Steps to reproduce

1.
2.
3.

## Recent changes

<!-- What was changed just before this broke? Link to commits or describe. -->

---

## Investigation notes

<!-- Filled by the agent during triage. -->

### Attempt 1 — [YYYY-MM-DD]

- Files read:
- Tests run:
- Web searches:
- Findings:

### Attempt 2 — [YYYY-MM-DD]

- ...

---

## Root cause

**What broke:** [The invariant or assumption that failed]

**Why it happened:** [The chain of events that led to the failure]

---

## Fix summary

| File | Change |
|------|--------|
| | |
| | |

**Regression test added:** `path/to/test_file.py::test_name`

---

## Verification checklist

- [ ] Root cause identified and documented
- [ ] Fix addresses root cause, not symptom
- [ ] Regression test fails without fix, passes with it
- [ ] Lint/typecheck pass
- [ ] Owning toolchain tests pass
- [ ] Original scenario verified end-to-end
