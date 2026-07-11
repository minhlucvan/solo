# Collaboration Flow — Debug & Fix Mode

## The loop: Report → Understand → Red test → Green fix → Verify

The agent and human work together to find and fix bugs. The core pattern is
**Red → Green**: first confirm the bug with a failing test (Red), then fix
the code to make it pass (Green). The test is both proof of understanding and
the permanent regression guard.

```
  HUMAN                    AGENT                      CODEBASE
  ─────                    ─────                      ────────
    │                        │                           │
    │  /solo:debug           │                           │
    │  "button is broken"    │                           │
    │──────────────────────▶│                           │
    │                        │  ── INVESTIGATE ──       │
    │                        │  Read component source   │
    │                        │──────────────────────────▶│
    │                        │  Run failing gate        │
    │                        │──────────────────────────▶│
    │                        │  Web search solution     │
    │                        │                           │
    │  Diagnosis + plan      │                           │
    │◀──────────────────────│                           │
    │                        │                           │
    │                        │  ── RED TEST ──          │
    │                        │  Write failing test      │
    │                        │──────────────────────────▶│
    │                        │  Run test → FAILS (Red)  │
    │                        │◀──────────────────────────│
    │  "Red test confirmed"  │                           │
    │──────────────────────▶│                           │
    │                        │                           │
    │                        │  ── GREEN FIX ──         │
    │                        │  Fix the code            │
    │                        │──────────────────────────▶│
    │                        │  Run test → PASSES (Green)│
    │                        │◀──────────────────────────│
    │                        │  Run lint + typecheck    │
    │                        │──────────────────────────▶│
    │                        │  Run full test suite     │
    │                        │──────────────────────────▶│
    │  "Fix ready, verify"   │                           │
    │◀──────────────────────│                           │
    │                        │                           │
    │  ── VERIFY ──          │                           │
    │  Human tests in        │                           │
    │  their environment     │                           │
    │                        │                           │
    │  "Approved"            │                           │
    │──────────────────────▶│  Document root cause      │
```

## Phases in detail

### 1. Report

The human starts the session. Provide:
- What you see (screenshot, error message, unexpected output)
- What you expected
- Where it happens (URL, component, API endpoint, test)
- Steps to reproduce
- Environment (OS, browser, Node/Python version, branch)
- Recent changes that may have triggered it

### 2. Understand (Investigate)

The agent investigates:
1. Read the relevant source code — trace the data flow from symptom to root
2. Run the failing gate to confirm the issue
3. For FE: read the component, props, state, effects, styles
4. For BE: follow systematic triage — reproduce → localize → reduce
5. Web search for unfamiliar errors, library APIs, or known patterns

Then diagnose: what broke, why, and what the fix plan is.

### 3. Red test

This is the critical step. Before touching fix code, write a test that fails
on the bug. The test can be:

- **Automated** (preferred): a unit, integration, or snapshot test. Run it to
  confirm it fails. `pnpm test -- -t "test_name"` or `uv run pytest -q -k test`
- **Manual**: exact steps for the human to run in their environment. The human
  reports pass/fail.

The red test confirms you truly understand the bug. Show the failure to the
human and get their confirmation before proceeding.

### 4. Green fix

After the human confirms the Red test:
1. Apply the minimal code change needed to turn the test Green
2. Run the test again — it should pass
3. Run the owning toolchain's gates (lint + typecheck + full test suite)
4. The Red test **stays** — it's now the regression guard
5. Report what changed and what the human should verify

### 5. Verify

The human tests in their own environment. If it works → approve. If not →
report the new observation and loop back to step 2.

### 6. Approve

The human says "approved." The agent documents the root cause and the fix
so the team learns from the bug.
