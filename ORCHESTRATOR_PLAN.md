# Solo Fleet — Python Session Orchestrator Plan

> **Status**: Proposal | **Owner**: minh.lucvan | **Date**: 2026-07-11
> **Branch**: `claude/python-session-orchestrator-stedz2`
> **Goal**: Speed up Solo by moving from *single-session intra-workflow parallelism* to a
> *multi-process fleet* of `claude -p` sessions managed from Python — one **orchestrator**
> session dispatching many **worker** sessions, pipelining the SDLC **across** changes
> (ship feature A while spec'ing feature B) instead of running the backlog sequentially.

---

## 0. Decision (2026-07-11): no Python — parallelize the Workflow driver

The Workflow tool already provides everything needed for the *in-session* fleet: parallel
fan-out (`parallel`), pipelining with no inter-stage barrier (`pipeline`), per-agent git
**worktree isolation** (`isolation:'worktree'`), and deterministic control flow. So the chosen
path is **not** the Python control plane below — it is a parallel Workflow driver:
**`.claude/workflows/develop-fleet.js`**, shipped alongside this doc.

`develop-fleet.js` implements the §3 parallelization model natively: assess + the whole spec
stage run concurrently across the backlog (per-change scratchpads, zero git writes), each
change is implemented in its own git worktree concurrently, and the only single-writer steps
(contract-sync, merge-to-base, regression) are serialized behind an async mutex. Milestones are
ordered waves with a Product-Owner exit-gate barrier between them.

**One hard limit to keep in mind:** the harness caps *concurrent* `agent()` calls at
`min(16, cores-2)` per workflow. "24 workers" therefore means *24+ units kept in flight with
~16 executing at any instant and the rest queued* — the driver is shaped to keep that ceiling
saturated, not idle. The Python control plane (§2 onward) remains the design of record for the
day you need to cross a boundary the in-session tool cannot: >16 true-concurrent, durability
across session death, cron/webhook triggers, or a standing control plane you poke from outside.
Until then, `develop-fleet.js` is the implementation.

---

## 1. Motivation

### 1.1 The current bottleneck

Solo already parallelizes — but only **inside one Claude session**. `pipeline-driver.js`
runs on the Workflow tool and uses `agent()` / `parallel()` / `pipeline()` to fan out work
(e.g. the 6-axis spec review runs 6 critics concurrently). That is *intra-change,
intra-phase* parallelism.

The whole backlog, however, is driven by **one orchestrator context on one OS process**:

- **One token budget / one wall-clock timeline.** When the driver is deep in `ship-code`
  for change *N*, nothing is happening for change *N+1*.
- **Changes are processed one at a time**, in dependency (numeric) order.
- **Phases within a change are a strict chain**: `assess → draft → spec-review → contract →
  handoff → ship → code-review → regression`. Change *N* must finish before *N+1* starts.
- **No true isolation** — every agent edits the same working tree, so two features cannot be
  implemented at the same time without clobbering each other.

The result: even though each phase is internally parallel, **the pipeline itself is a
sequence**. A 10-change backlog takes ~10× a single change wall-clock.

### 1.2 The opportunity (from the references)

**[Cloudflare Claude Managed Agents](https://blog.cloudflare.com/claude-managed-agents/)** —
the agent loop runs on Anthropic's platform; a **control plane** gives *each session its own
sandbox*, routes per-session egress, persists state across session sleeps, and tears the
sandbox down at the end. The lesson: **one control plane, N isolated sessions, each with its
own environment and lifecycle.**
([docs](https://developers.cloudflare.com/sandbox/tutorials/claude-managed-agents/) ·
[repo](https://github.com/cloudflare/claude-managed-agents))

**[claudeman](https://github.com/minhlucvan/alphaedges/tree/main/libs/claudeman)** — a
distributed worker system that spawns many `claude -p` **OS subprocesses**, tracks them in
SQLite, queues them with Huey, and exposes a clean programmatic surface:

| Primitive | What it does |
|---|---|
| `run_tracked(cmd, kind=…)` / `capture(proc)` | spawn a `claude -p` subprocess, stream stdout → log file + DB, record return code |
| `enqueue_job(kind, workflow_path, args, priority)` | create a `Job` row; a Huey consumer picks it up |
| `run_workflow(job_id, …)` (`@huey.task`) | the worker task: builds `claude -p "Run the workflow at …"` argv, runs it tracked, extracts result JSON |
| `ClaudeTask.spawn/send/wait/on/cancel` | high-level handle — fire a workflow, poll status, push a follow-up message, react to `done`/`error` |
| `push_message` / `resume_session` | continue an existing session via `claude -p --resume <id>` |
| `Job / Session / Worker / LogEntry` (SQLAlchemy) | persistent, queryable fleet state |
| `claudeman` CLI + `cleanup`, heartbeats, `drain_worker` | observability & ops |

The lesson: **Python owns the fleet.** Sessions are real processes, so parallelism is bounded
by machine cores (and the API), *not* by a single context window. Everything is persistent,
resumable, and observable.

### 1.3 The synthesis

Bring the claudeman control-plane pattern **into Solo** as a new bottom layer — **Solo Fleet**
— and add a **phase-pipelining scheduler** on top of it. Instead of `pipeline-driver.js` being
the single conductor, a Python daemon (optionally *fronted* by a thin orchestrator Claude
session) dispatches each `(change, phase)` step as its own `claude -p` worker running the
existing Solo workflow (`spec-change.js`, `ship-code.js`, …), inside its own **git worktree**.

The backlog stops being a queue you drain one item at a time and becomes an **assembly line**
where every station is busy: change A is being shipped, B is in spec-review, C is being
proposed — all at once.

---

## 2. Target architecture

```
┌──────────────────────────────────────────────────────────────────────┐
│  Layer 5: Orchestrator session (optional, thin)                        │
│  A single `claude -p` "conductor" that talks to the fleet via the      │
│  solo-fleet CLI/API: reads the board, decides what to dispatch next,   │
│  answers humans. Can be replaced by the pure-Python scheduler daemon.  │
└───────────────────────────────┬──────────────────────────────────────┘
                                │  enqueue / status / logs
┌───────────────────────────────▼──────────────────────────────────────┐
│  Layer 4: Solo Fleet control plane  (NEW — solo/fleet/)               │
│                                                                        │
│   Scheduler ── dependency + phase-aware; WIP limits; picks ready      │
│      │          (change, phase) steps and enqueues them                │
│      ▼                                                                  │
│   Job queue (Huey/SQLite)  ──►  Workers (N consumers)                  │
│      │                              │  each runs one step               │
│      ▼                              ▼                                   │
│   Session runner: `claude -p "run workflow X" --worktree` (tracked)   │
│   SQLite: Job · Session · Worker · LogEntry · Step   (persistent)     │
└───────────────────────────────┬──────────────────────────────────────┘
                                │  spawns
┌───────────────────────────────▼──────────────────────────────────────┐
│  Layer 3: Solo Workflows (EXISTING .js — reused unchanged as units)   │
│  propose · spec-change · spec-pr · ship-plan · ship-code · review …   │
└───────────────────────────────┬──────────────────────────────────────┘
┌───────────────────────────────▼──────────────────────────────────────┐
│  Layer 2: Solo Python tooling (EXISTING)                              │
│  solo-state · solo-deps · solo-status · solo-spec · solo-gate …       │
└───────────────────────────────┬──────────────────────────────────────┘
┌───────────────────────────────▼──────────────────────────────────────┐
│  Layer 1: Isolation & contract system (EXISTING + git worktrees)     │
│  OpenSpec contracts · per-module .solo/state.json · git worktree/branch│
└──────────────────────────────────────────────────────────────────────┘
```

**What is new:** Layer 4 (`solo/fleet/`) and the optional Layer 5 conductor.
**What is reused as-is:** every Solo workflow (Layer 3) and every Python tool (Layer 2) — the
fleet treats each workflow as a black-box **unit of work** invoked via `claude -p`.

---

## 3. The parallelization model — pipelining the SDLC

This is the heart of the plan. Model the SDLC as a **staged pipeline** and keep every stage
busy across the backlog.

### 3.1 Stages of one change

```
 propose → spec → spec-pr(MERGE) → plan → ship → code-review → regression → archive
 └──────── contract half ────────┘ │ └──────────── code half ──────────────┘
                     hard barrier ──┘  (contract must be on main before ship)
```

### 3.2 The two hard ordering rules (everything else is free to overlap)

1. **Per change, stages are ordered** — you cannot `ship` before the `contract` for that
   change is merged to main. (Solo already enforces this: `ship-code` asserts the contract is
   on base.)
2. **Cross-change dependencies** — change B `depends_on` A ⇒ B's `ship` cannot start until A
   is shipped/archived. (`solo-deps` already computes this topological order.)

**Given only those two rules, the scheduler can run any number of changes at different stages
simultaneously.** Concretely, the states below are all legal *at the same instant*:

| Change | Stage | Worker |
|---|---|---|
| `add-auth` | `ship` (worktree A) | worker-1 |
| `add-billing` | `spec-review` (worktree B) | worker-2 |
| `add-search` | `propose` | worker-3 |
| `add-notifications` | *blocked* — waits on `add-auth` ship | — (deferred) |

This is exactly the user's ask: **"ship one and spec the next in parallel; ship parallel
features."**

### 3.2a Two axes of fan-out (and local-only scale)

With **local-only workers** (no remote sandbox provisioning), one machine can host a large
fleet — target **up to ~24 concurrent `claude -p` workers** bounded by cores + API rate. The
fleet fans out on **two independent axes** at the same time, and the scheduler mixes both into
one worker pool:

1. **Module axis (breadth).** Solo's multi-module engine already gives every submodule its own
   `modules/<name>/.solo/` state and `.solo/spec/` tree. The fleet runs **each submodule's
   pipeline as its own worker** — `modules/core`, `modules/api`, `modules/web` all advancing
   their backlogs concurrently, exactly as independent teams would. `solo-deps` provides the
   topological order; independent modules run fully in parallel, dependents defer.
2. **Feature axis (depth).** *Within* a module (or at the project root), the fleet
   simultaneously spawns **new-feature workers** — a `spec` worker authoring the contract for
   feature X while a `ship` worker implements feature Y and a `propose` worker scaffolds
   feature Z.

So a single `solo-fleet up --workers 24` can have, at one instant:

```
 module core   ▸ ship   add-auth        (worktree, worker-1)
 module core   ▸ spec   add-rbac        (worktree, worker-2)
 module api    ▸ ship   rate-limiter    (worktree, worker-3)
 module api    ▸ plan   webhooks        (worker-4)
 module web    ▸ propose settings-page  (worker-5)
 root          ▸ spec   new-feature-idea (worker-6)
 …                                        … up to max_workers busy
```

The scheduler treats `(module, change, stage)` as the schedulable unit; module dependencies
gate across modules, change dependencies gate within a module, and WIP limits keep the total
live-worker count at the machine's ceiling.

### 3.3 The scheduler loop (pure Python, deterministic)

```python
while backlog_not_done():
    board = read_board()                    # solo-status + .solo/state per change
    ready = []
    for change in board.changes:
        stage = next_stage(change)          # first incomplete stage
        if stage is None:                   # archived
            continue
        if not deps_satisfied(change, board):   # rule 2
            continue
        if not stage_ready(change, stage):      # rule 1 (e.g. contract merged?)
            continue
        ready.append((change, stage, priority(change, stage)))

    # WIP limits keep the machine from oversubscribing cores / API
    for change, stage, _ in pick(ready, wip_limits):
        if not already_running(change):     # one live worker per change at a time
            enqueue_step(change, stage)      # → claude -p worker in its own worktree

    wait_for_any_worker_to_finish_or_tick()  # event-driven; workers report via SQLite/webhook
```

`wip_limits` is a small policy object, e.g.:

```yaml
fleet:
  mode: local               # local | remote — local packs many workers on one host
  max_workers: 24           # global concurrent claude -p processes (local-only ceiling)
  max_per_stage:
    ship: 12                # at most 12 features being implemented at once
    spec-review: 8
  max_per_module: 4         # cap live workers per submodule so no module starves the pool
  one_worker_per_change: true
  isolation: worktree       # every ship/spec runs in its own git worktree
```

### 3.4 Why this is faster (and by how much)

- **Sequential today:** wall-clock ≈ Σ(all stages of all changes).
- **Pipelined:** wall-clock ≈ *critical path of the dependency DAG* + queueing, bounded below
  by `max(stage_time)`. For an N-change backlog with a shallow dependency graph and enough
  workers, this trends from **O(N)** toward **O(depth of the DAG)** — often a 3–6× wall-clock
  reduction on a 6–10 change milestone, limited by `max_workers` and the API rate.

---

## 4. Isolation: the enabler for parallel shipping

Parallel `ship-code` workers **must not share a working tree**. Solo already has the pieces:

- `ship-code`/`ship-plan` accept a **`--worktree`** flag and there are `EnterWorktree` /
  `ExitWorktree` primitives.
- Each worker gets `../<project>-<change>/` on branch `feat/<change>` (spec workers on
  `spec/<change>`). The main checkout stays clean on `base`.

**Fleet responsibilities around isolation:**

| Concern | Mechanism |
|---|---|
| Two workers editing the same files | one git worktree + branch per change; `isolation: worktree` |
| Concurrent `.solo/state.json` writes | **partition state per change/module** (each has its own `.solo/state.json`); the fleet DB is the only shared, serialized store |
| Contract merges racing | `spec-pr` merge is a **serialized critical section** (single-writer to `main`); the scheduler merges one contract at a time |
| Worktree cleanup | fleet removes the worktree on `archive` / on worker death (claudeman-style `cleanup`) |
| Rebasing parallel branches | after each contract lands on `main`, in-flight `feat/*` branches rebase in their worktree before merge (fast-forward gate already exists in `ship-code`) |

---

## 5. Module design — `solo/fleet/`

Direct adaptation of claudeman, renamed and Solo-flavored. ~5 new files + CLI wiring.

```
solo/fleet/
├── __init__.py        # public API: enqueue_step, board, tail, push, resume, FleetTask
├── models.py          # SQLAlchemy: Job, Session, Worker, LogEntry, Step   (claudeman _models.py + Step)
├── db.py              # engine/session factory + init_db                    (claudeman _db.py)
├── runner.py          # run_tracked / capture / push_message / resume / cleanup  (claudeman _session.py)
├── queue.py           # Huey app + run_step task                           (claudeman _huey.py + _tasks.py)
├── jobs.py            # enqueue/status/list/kill/resume                     (claudeman _jobs.py)
├── task.py            # FleetTask.spawn/send/wait/on/cancel                 (claudeman _task.py)
├── scheduler.py       # NEW: the phase-pipelining loop of §3.3
├── board.py           # NEW: read Solo state → per-change stage + readiness
├── policy.py          # NEW: WIP limits, priorities, dependency gates
└── cli.py             # `solo-fleet` Typer app
```

### 5.1 The one genuinely new concept: `Step`

claudeman's `Job` maps a *workflow run*. Solo needs a `Step` = **`(change, stage)`** with the
mapping to the concrete workflow + args:

```python
STAGE_WORKFLOWS = {
  "propose":     (".claude/workflows/propose.js",      lambda c: {"prompt": c.brief}),
  "spec":        (".claude/workflows/spec-change.js",  lambda c: {"change": c.slug, "worktree": True}),
  "spec-pr":     (".claude/workflows/spec-pr.js",      lambda c: {"change": c.slug}),   # serialized
  "plan":        (".claude/workflows/ship-plan.js",    lambda c: {"change": c.slug}),
  "ship":        (".claude/workflows/ship-code.js",    lambda c: {"change": c.slug, "worktree": True}),
  "code-review": (".claude/workflows/author-review.js",lambda c: {"change": c.slug}),
  "archive":     (".claude/workflows/merge-pr-code.js",lambda c: {"change": c.slug}),
}
```

A `Step` is enqueued as a claudeman `Job` (`kind = "solo:<stage>"`, `labels = {change}`) and
executed by the reused `run_workflow`/`run_tracked` machinery — **no change to how a session
is spawned**, only *what* gets spawned and *when*.

### 5.2 Public API sketch

```python
from solo.fleet import Fleet

fleet = Fleet(project=".", policy="solo.yaml")

# One-shot: pipeline the whole backlog to completion
fleet.run(goal="ship milestone M1")           # blocks, streams a live board

# Programmatic, claudeman-style
step = fleet.enqueue("ship", change="add-auth")
step.on("done", lambda r: print("shipped", r))
board = fleet.board()                          # [{change, stage, worker, status, worktree}]
fleet.tail("add-auth")                         # live logs
fleet.push("add-auth", "rebase onto main first")  # nudge a live worker
```

### 5.3 CLI surface (`solo-fleet`)

```
solo-fleet up            --workers 6            # start scheduler + N consumers
solo-fleet run           --goal "milestone M1"  # drive backlog to done, live board
solo-fleet board                                # snapshot: change × stage × worker
solo-fleet enqueue ship  --change add-auth
solo-fleet tail   <change|session>
solo-fleet push   <change> "message"
solo-fleet logs   --kind solo:ship --status running
solo-fleet workers                              # heartbeats, tasks done/failed
solo-fleet cleanup --older-than 7 [--kill]      # prune sessions + dead worktrees
```

---

## 6. Orchestrator session (Layer 5) — optional but powerful

Two ways to drive the fleet; ship the daemon first, add the conductor later.

**(a) Pure-Python daemon (default).** `solo-fleet up` runs `scheduler.py` + Huey consumers.
Deterministic, cheap, no LLM in the control loop. Best for CI / unattended runs.

**(b) Conductor session (for judgment calls).** A single long-lived `claude -p` session that
*uses* the `solo-fleet` CLI as tools. It reads the board, decides priorities when the DAG is
ambiguous, triages a worker that failed twice, talks to the human, and re-plans the roadmap.
It never edits code — it only dispatches and reasons. This is the true "**main orchestrator
managing many workers**" shape from the ask, and it maps cleanly onto the existing
`orchestrator` skill (`.claude/skills/orchestrator/`).

The daemon and the conductor are not exclusive: the daemon handles the mechanical scheduling;
the conductor is woken (via `push_message`) only for decisions the policy can't make.

---

## 7. Observability

Inherited from claudeman, surfaced for Solo:

- **SQLite is the source of truth** — `Job/Session/Worker/LogEntry/Step`. Every worker streams
  stdout to a per-session log file *and* `LogEntry` rows.
- **`solo-fleet board`** — the live assembly-line view (change × stage × worker × age).
- **`solo-fleet tail <change>`** — follow one feature's worker in real time.
- **Heartbeats + `drain_worker`** — detect dead workers, stop scheduling to a draining node.
- **PR webhooks** — a shipped worker opens a PR; the existing `subscribe_pr_activity` loop can
  feed CI/review events back to the conductor for autofix.

---

## 8. Phased rollout

| Phase | Deliverable | Exit criterion |
|---|---|---|
| **P0 — Vendor** | Port claudeman into `solo/fleet/` (`models/db/runner/queue/jobs/task`), rename, add tests | `solo-fleet enqueue`/`tail`/`workers` run a single `claude -p` echo workflow end-to-end; DB populated |
| **P1 — Steps** | `Step` mapping + `board.py` (Solo state → stage/readiness) | `solo-fleet board` shows every backlog change with its correct next stage |
| **P2 — Scheduler (no isolation)** | `scheduler.py` + `policy.py`; dependency + stage gates; WIP=1 | drives a real 2-change backlog to done, one worker at a time, matching `pipeline-driver.js` output |
| **P3 — Isolation** | Per-change git worktrees; serialized contract merges; state partitioning | two `ship` workers implement two independent features **concurrently** without clobbering; both PRs open |
| **P4 — Pipelining** | Raise WIP limits; overlap stages across changes (ship A ∥ spec B) | measured wall-clock beats sequential `pipeline-driver.js` on a 6-change milestone |
| **P5 — Conductor** | Thin `claude -p` orchestrator session over the CLI; failure triage; human I/O | conductor re-prioritizes and recovers a twice-failed worker without human help |
| **P6 — Ops** | `cleanup`, heartbeats, cron entrypoints, budget accounting per worker | unattended overnight run of a full milestone; clean teardown |

P0–P2 are a faithful claudeman port + a scheduler; **P3 is the critical new engineering**
(isolation is what unlocks true parallel shipping). P4 is where the speedup is realized.

---

## 9. Risks & mitigations

| Risk | Mitigation |
|---|---|
| **API rate limits / cost** from many concurrent sessions | `fleet.max_workers` + per-stage caps; per-worker budget accounting in the `Job` row; backpressure when the shared token budget is low |
| **Merge races to `main`** (contracts & code) | single-writer critical section for merges; scheduler serializes `spec-pr` and final `ship` merges; branches rebase before FF-merge |
| **Worktree sprawl / disk** | `cleanup` prunes worktrees on archive + dead workers; cap concurrent worktrees = `max_workers` |
| **Concurrent `.solo/state.json` corruption** | state is already **partitioned per change/module**; the only shared store is the serialized SQLite DB; no worker writes another change's state |
| **A worker hangs** | heartbeats + timeouts (`FleetTask.wait(timeout=…)`); `kill_job` + re-enqueue with `max_attempts` |
| **Non-determinism vs today's driver** | scheduler decisions are deterministic given the board; the LLM conductor is *advisory* and only invoked at explicit decision gates |
| **Debuggability of parallel runs** | every step is one session with its own log + DB rows; `board`/`tail` reconstruct exactly what ran where |

---

## 10. Relationship to the existing `pipeline-driver.js`

`pipeline-driver.js` is **not thrown away** — it is *decomposed*. Today it is a monolithic
in-session conductor; the fleet turns each of its phases into an independently-schedulable
`Step` run by the corresponding standalone workflow (which already exist:
`spec-change.js`, `ship-plan.js`, `ship-code.js`, `author-review.js`, `merge-pr-*.js`). The
driver's *sequencing logic* moves into `scheduler.py`; its *phase work* stays in the
workflows. Single-session mode remains available for small backlogs where process overhead
isn't worth it.

---

## 11. Immediate next step

Land **P0**: vendor claudeman into `solo/fleet/` (rename modules, swap the `casestudy/factory`
domain tasks for Solo's `Step`/stage model, keep `Job/Session/Worker/LogEntry` + `run_tracked`
+ Huey verbatim), add `solo-fleet` to `pyproject.toml` scripts, and prove one tracked
`claude -p` workflow round-trips through the DB. Everything above builds on that foundation.

---

### Sources
- Cloudflare — *Announcing Claude Managed Agents*: <https://blog.cloudflare.com/claude-managed-agents/>
- Cloudflare Sandbox docs — *Set up Claude Managed Agents*: <https://developers.cloudflare.com/sandbox/tutorials/claude-managed-agents/>
- `cloudflare/claude-managed-agents`: <https://github.com/cloudflare/claude-managed-agents>
- `claudeman` reference implementation: <https://github.com/minhlucvan/alphaedges/tree/main/libs/claudeman>
