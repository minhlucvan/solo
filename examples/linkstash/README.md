# linkstash — Solo example project

A tiny, **runnable** bookmark manager that demonstrates the full Solo project
layout: a parent orchestrator, two isolated modules developed behind an
interface contract, and an integration workspace that wires them together.

It's the worked example for [`docs/runbook.md`](../../docs/runbook.md).

```
linkstash/
├── solo.yaml                       # parent orchestrator config
├── .solo/state.json                # parent state (phase: develop)
├── docs/
│   ├── idea.md
│   └── interfaces/core--api.md     # the core::store interface contract
├── modules/
│   ├── core/                       # provider — in-memory store  (py)
│   │   ├── solo.yaml
│   │   ├── .solo/state.json
│   │   ├── src/store.py            # save / search / get / ping
│   │   └── tests/test_store.py
│   └── api/                        # consumer — CLI frontend      (py)
│       ├── solo.yaml
│       ├── .solo/state.json
│       ├── src/app.py              # linkstash add / find / ping
│       └── tests/test_app.py
└── integration/                    # wires api → real core
    ├── solo.yaml
    ├── .solo/state.json
    └── tests/test_e2e.py
```

## Prerequisites

From the **repo root** (one level above `examples/`):

```bash
uv sync          # installs the solo-* CLI tools + pytest
```

All commands below are run from **this directory** (`examples/linkstash/`).

## 1. Run the app

`linkstash` is a small CLI. By default it persists bookmarks to
`.linkstash.json` in the current directory, so data survives between commands.

```bash
uv run python modules/api/src/app.py add https://claude.ai "Claude"
uv run python modules/api/src/app.py add https://python.org "Python Home"
uv run python modules/api/src/app.py find python
uv run python modules/api/src/app.py ping
```

Expected:

```
saved [ab12cd34] Claude -> https://claude.ai
saved [ef56gh78] Python Home -> https://python.org
[ef56gh78] Python Home -> https://python.org
ok
```

> Point the store somewhere else with `LINKSTASH_DB=/path/to/db.json`, or unset
> it for a pure in-memory run.

## 2. Run the tests

```bash
uv run pytest modules integration -q      # 9 tests, all green
```

Each module tests in isolation; `integration/` proves the contract holds when
the real `core` provider replaces the stub.

## 3. Drive it with the Solo tools

These are the deterministic CLIs the Solo workflows call under the hood. Try
them against this project:

```bash
# Discover modules (dependency-ordered)
uv run solo-scout .

# Topological order of modules
uv run solo-deps .                 # -> ["core", "api"]

# Aggregate status dashboard
uv run solo-status .               # core: done, api: in_progress

# Generate an isolation stub from the interface contract
uv run solo-stub docs/interfaces/core--api.md

# Audit that core's real exports match the contract
uv run solo-audit modules/core docs/interfaces/core--api.md   # -> {"ok": true}

# Inspect / advance state
uv run solo-state read .solo/state.json
```

## How this maps to the runbook

| Runbook phase | What you see here |
|---|---|
| DECOMPOSE | `docs/interfaces/core--api.md` + `modules/*/solo.yaml` |
| DEVELOP | `modules/core` (done) and `modules/api` (in_progress) with their own state + tests |
| Isolation | `solo-stub` generates a fake of `core::store`; `api` develops against it |
| INTEGRATE | `integration/tests/test_e2e.py` swaps the stub for the real provider |
| Progress tracking | `solo-status .` aggregates every module's `.solo/state.json` |

## Try the next step

`api` is still `in_progress`. Mark it done and watch the dashboard update:

```bash
uv run solo-state complete modules/api/.solo/state.json develop --status done
uv run solo-status .
```
