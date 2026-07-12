export const meta = {
  name: 'develop-fleet',
  description:
    'Parallel fleet driver — ships the OpenSpec backlog with maximum in-session parallelism instead of one-change-at-a-time. Fans the whole backlog out across up to the harness concurrency ceiling of worker agents: every change is SPEC-ed concurrently (draft → 6-axis review → revise → report, each in its own per-change scratchpad — disjoint files, no git writes), then IMPLEMENTED concurrently in per-change git WORKTREES (isolation:"worktree" so parallel ships never clobber the shared tree), while the only single-writer steps — sync-contract-to-canonical, merge-feat-to-base, regression — are serialized behind an async mutex. Dependencies are honored (a change ships only after its upstreams are archived) and milestones are processed as ordered waves with a Product-Owner exit-gate barrier between them. This is the "ship feature A while spec-ing feature B while proposing feature C" model: keep every SDLC stage busy across the whole backlog. Falls back cleanly to pipeline-driver semantics per change.',
  phases: [
    { title: 'Discover', detail: 'enumerate active changes; self-heal any crashed prior run' },
    { title: 'Assess', detail: 'read every change state in parallel (milestone, deps, stage flags)' },
    { title: 'Spec', detail: 'draft + 6-axis review + revise + report — ALL changes concurrently (worktree-free, per-change scratchpad)' },
    { title: 'Contract', detail: 'sync approved delta specs → canonical (serialized single-writer, dependency order)' },
    { title: 'Ship', detail: 'implement each change in its OWN git worktree — concurrently' },
    { title: 'Merge', detail: 'merge each ready worktree branch → base + archive (serialized mutex)' },
    { title: 'Regression', detail: 'whole-app gates on base after each merge (serialized)' },
    { title: 'PO-gate', detail: 'Product-Owner acceptance per shipped change' },
    { title: 'Milestone-gate', detail: 'exit-gate barrier between milestone waves' },
  ],
}

// ============================================================================
// CONCURRENCY MODEL (read this before editing)
// ----------------------------------------------------------------------------
// The Workflow harness caps CONCURRENT agent() calls at min(16, cores-2) per
// workflow; excess calls QUEUE and start the instant a slot frees. So "24
// workers" means: we submit the whole backlog (24+ units) and keep the machine
// SATURATED — ~16 agents executing at any instant, the rest queued, zero idle
// slots. This driver is the shape that saturates that ceiling across the whole
// backlog rather than draining it one change at a time.
//
// What is safe to parallelize vs. what must be serialized:
//   • SPEC (draft/review/revise/report)  -> massively parallel. Each change
//     writes ONLY .solo/spec/changes/<c>/ and .pipeline/<c>/ and commits NOTHING
//     to git. Disjoint paths => no collision.
//   • IMPLEMENT (ship)                    -> parallel, but in a per-change git
//     WORKTREE (isolation:'worktree'). Worktrees share .git object db, so the
//     feat/<c> branch a worker commits persists for the serialized merge step.
//   • CONTRACT sync / MERGE to base / REGRESSION -> SINGLE-WRITER on the shared
//     checkout. Serialized behind mutex() so at most one runs at a time even
//     while 16 changes are otherwise in flight.
//   • Cross-change deps: a change SHIPS only after its upstreams are archived
//     (awaits their done-signal). SPEC ignores deps (spec-ahead is the point).
//   • Milestones: ordered waves; a Product-Owner exit-gate barrier runs between
//     waves and can HALT the run.
// ============================================================================

// ---------------------------------------------------------------- args
let A = typeof args === 'string' ? JSON.parse(args) : args
A = A || {}
const mode = A.mode || 'full'            // 'full' = spec→ship backlog | 'spec' = spec-only fan-out
const base = A.base || 'main'
const date = A.date || '2026-07-11'
const dryRun = !!A.dryRun
const only = Array.isArray(A.changes) ? A.changes : null   // explicit change list (optional)
const startFrom = A.startFrom || null
const maxChanges = A.maxChanges ?? 999
const maxRevisions = A.maxRevisions ?? 2        // spec revise loop
const maxCodeRevisions = A.maxCodeRevisions ?? 2 // ship code-revise loop
const maxPoRevisions = A.maxPoRevisions ?? 2
const regressionGate = A.regressionGate !== false
const poGate = A.poGate !== false
const milestoneGate = A.milestoneGate !== false
const continueOnFailure = A.continueOnFailure !== false
const reserve = A.reserveTokens || 60000
// Soft fan-out hints. The harness caps real concurrency at min(16,cores-2); these
// only shape how many thunks we submit per parallel() batch so a huge backlog does
// not build an unbounded promise set. Tune per machine (e.g. 24 on a big host).
const specBatch = A.specBatch ?? 24
const shipBatch = A.shipBatch ?? 24

const reserveHit = () => budget && budget.total && budget.remaining() < reserve
const SKILL = (name) => `the \`${name}\` skill (.claude/skills/${name}/SKILL.md)`
const PAD = (c) => `.pipeline/${c}`
const isOpen = (f) => f && /blocker|required/i.test(f.severity || '')

// ---------------------------------------------------------------- schemas (mirror pipeline-driver)
const OK = { type: 'object', additionalProperties: false, required: ['ok'], properties: { ok: { type: 'boolean' }, notes: { type: 'string' } } }
const ASSESS = {
  type: 'object', additionalProperties: false,
  required: ['exists', 'archived', 'hasProposal', 'hasDeltaSpecs', 'specApproved', 'specMerged', 'handoffExists', 'depsUnmet'],
  properties: {
    exists: { type: 'boolean' }, archived: { type: 'boolean' }, hasProposal: { type: 'boolean' },
    hasDeltaSpecs: { type: 'boolean' }, specApproved: { type: 'boolean' }, specMerged: { type: 'boolean' },
    handoffExists: { type: 'boolean' }, tasksAllDone: { type: 'boolean' }, capability: { type: 'string' }, milestone: { type: 'string' },
    depsUnmet: { type: 'array', items: { type: 'string' } }, notes: { type: 'string' },
  },
}
const REVIEW_SUMMARY = {
  type: 'object', additionalProperties: false, required: ['axis', 'summary', 'openCount', 'totalCount'],
  properties: { axis: { type: 'string' }, summary: { type: 'string' }, openCount: { type: 'integer' }, totalCount: { type: 'integer' } },
}
const TALLY = { type: 'object', additionalProperties: false, required: ['open', 'total'], properties: { open: { type: 'integer' }, total: { type: 'integer' } } }
const DRAFT = {
  type: 'object', additionalProperties: false, required: ['change', 'specsDrafted'],
  properties: { change: { type: 'string' }, designDrafted: { type: 'boolean' }, tasksDrafted: { type: 'boolean' }, specsDrafted: { type: 'boolean' }, capability: { type: 'string' }, validateStatus: { type: 'string' }, notes: { type: 'string' } },
}
const REVISE_SUMMARY = { type: 'object', additionalProperties: false, required: ['applied', 'validatePass', 'remainingOpen'], properties: { applied: { type: 'integer' }, validatePass: { type: 'boolean' }, remainingOpen: { type: 'integer' }, notes: { type: 'string' } } }
const SHIP = {
  type: 'object', additionalProperties: false, required: ['ready', 'branch'],
  properties: { ready: { type: 'boolean' }, branch: { type: 'string' }, commits: { type: 'integer' }, stage: { type: 'string' }, notes: { type: 'string' } },
}
const PO = {
  type: 'object', additionalProperties: false, required: ['verdict', 'feedback'],
  properties: { verdict: { type: 'string', enum: ['accept', 'revise', 'reject', 'not-verifiable'] }, feedback: { type: 'array', items: { type: 'string' } }, evidence: { type: 'string' }, notes: { type: 'string' } },
}

const BASE_AXES = [
  { key: 'structure', title: 'Structure & validity', brief: 'solo-spec validate --strict passes; Purpose + Requirements; SHALL/MUST; >=1 Scenario each; ADDED/MODIFIED/REMOVED/RENAMED format. Structural failures are Blockers.' },
  { key: 'clarity', title: 'Clarity & KISS', brief: 'one requirement = one behavior; plain-language bodies; specific requirement names.' },
  { key: 'testability', title: 'Testability', brief: 'every scenario decidable with concrete literals; definite WHEN/THEN; edge/negative scenarios.' },
  { key: 'minimality', title: 'Minimality & YAGNI', brief: 'only in-scope behavior; future options in design.md, not reqs; no requirement that changes no test.' },
  { key: 'consistency', title: 'Consistency & DRY', brief: 'each behavior defined once; consistent glossary; no contradiction with the brief/CLAUDE.md (Blocker).' },
  { key: 'completeness', title: 'Completeness', brief: 'every proposal claim -> req; every req -> scenario + task; every task -> req; design.md records decisions.' },
]
const UX_AXIS = { key: 'ux-consistency', title: 'UX Pattern Consistency', brief: 'for UI changes with a ui.md: screens map to abstract flows; components reuse the design language; states covered.' }
const reviewSkill = SKILL('spec-review-and-quality')

// ---------------------------------------------------------------- async mutex (single-writer git sections)
// tail is a promise chain; each critical section runs only after the previous resolves.
function mutex() {
  let tail = Promise.resolve()
  return (fn) => { const run = tail.then(fn, fn); tail = run.then(() => {}, () => {}); return run }
}
const gitLock = mutex()   // serializes contract-sync + merge-to-base + regression on the shared checkout

// ---------------------------------------------------------------- deferred signals (dependency gating)
// Each change gets a promise that resolves when it is archived/shipped so downstream ships can await it.
// `settled`/`value` let a downstream decide WITHOUT awaiting when the upstream is outside its concurrent
// batch (awaiting a not-yet-started upstream would deadlock the batch barrier).
function deferred() {
  let resolve; const promise = new Promise((r) => { resolve = r })
  const d = { promise, settled: false, value: undefined, resolve: (v) => { d.settled = true; d.value = v; resolve(v) } }
  return d
}

// ---------------------------------------------------------------- low-level helpers
async function shell(label, ph, script) {
  try { return await agent(`${script}\nReturn { ok: true } on success, { ok: false, notes } otherwise.`, { schema: OK, label, phase: ph, agentType: 'general-purpose', model: 'haiku', effort: 'low' }) }
  catch (e) { log(`${label}: ${e.message}`); return null }
}
async function tallyReview(padDir) {
  try {
    const res = await agent(
      [
        `Count spec-review findings recorded under "${padDir}/". Bash only, READ-ONLY. Each "${padDir}/*.json" is a JSON array of objects with a "severity" field.`,
        `open = number of elements whose severity is "Blocker" or "Required" (case-insensitive) across ALL files. total = number of ALL elements. Missing/empty/malformed file contributes 0.`,
        `Return { open, total }.`,
      ].join('\n'),
      { schema: TALLY, label: `tally:${padDir.split('/').slice(-2, -1)[0] || padDir}`, phase: 'Spec', agentType: 'general-purpose', model: 'haiku', effort: 'low' },
    )
    return res && typeof res.open === 'number' ? res : null
  } catch (e) { return null }
}

// ---------------------------------------------------------------- assess (read-only, parallel-safe)
async function assessChange(c) {
  return agent(
    [
      `Inspect the current state of OpenSpec change "${c}" so a resumable pipeline knows which phases are done. Bash only, READ-ONLY. Return JSON.`,
      `- exists: test -d .solo/spec/changes/${c}. archived: ls -d .solo/spec/changes/archive/*-${c} 2>/dev/null | head -1 non-empty ⇒ true.`,
      `- hasProposal: test -f .solo/spec/changes/${c}/proposal.md. hasDeltaSpecs: find .solo/spec/changes/${c}/specs -name spec.md 2>/dev/null | wc -l > 0.`,
      `- capability: ls -1 .solo/spec/changes/${c}/specs 2>/dev/null | head -1.`,
      `- milestone: from proposal.md, the milestone tag (M followed by a digit, e.g. "M1","M1.5"); "" if none.`,
      `- specApproved: grep -qi "Verdict: *APPROVE" .solo/spec/changes/${c}/review/REVIEW.md 2>/dev/null.`,
      `- specMerged: for EVERY capability dir D in .solo/spec/changes/${c}/specs/, canonical .solo/spec/specs/D/spec.md exists. All exist ⇒ true; no delta specs ⇒ false.`,
      `- handoffExists: test -f .handoff/${c}/plan.json.`,
      `- tasksAllDone: in tasks.md, true iff >=1 checkbox and NONE are "[ ]" open (grep -c "[ ]" == 0 AND grep -c "[x]" > 0); no checkboxes ⇒ false.`,
      `- depsUnmet: from proposal.md "## Depends on", upstream change ids (c[0-9]{4}) BEFORE the first "unblock". For each, MET iff ls -d .solo/spec/changes/archive/*-D-* is non-empty. depsUnmet = ids NOT met. No section ⇒ [].`,
      `Return { exists, archived, hasProposal, hasDeltaSpecs, specApproved, specMerged, handoffExists, tasksAllDone, capability, milestone, depsUnmet, notes }.`,
    ].join('\n'),
    { schema: ASSESS, label: `assess:${c}`, phase: 'Assess', agentType: 'general-purpose' },
  )
}

// ---------------------------------------------------------------- SPEC stage (parallel-safe: no git writes)
async function specStage(c, st) {
  if (st.specApproved) return { verdict: 'approve', capability: st.capability || '', openCount: 0 }
  let capability = st.capability || ''

  if (!st.hasDeltaSpecs) {
    const draft = await agent(
      [
        `Draft OpenSpec artifacts for change "${c}". Bash + Write. Root: .solo/spec/changes/${c}/. Do NOT run any git command.`,
        `Read proposal.md first (What/Why + "## Depends on"). Then:`,
        `1. Derive a kebab capability name. 2. design.md: architecture decisions, boundaries, interfaces/types, data flow (2-4 paras).`,
        `3. tasks.md: 3-8 numbered tasks. Keep any existing "## Depends on". 4. specs/<capability>/spec.md: "## ADDED Requirements", each SHALL/MUST with >=1 "#### Scenario:" using concrete WHEN/THEN literals.`,
        `5. solo-spec validate "${c}" --strict --no-interactive.`,
        `Return { change, designDrafted, tasksDrafted, specsDrafted, capability, validateStatus, notes }.`,
      ].join('\n'),
      { schema: DRAFT, label: `draft:${c}`, phase: 'Spec', agentType: 'general-purpose' },
    )
    if (!draft || !draft.specsDrafted) return { verdict: 'revise', capability, openCount: -1, fail: draft ? (draft.notes || 'no specs drafted') : 'draft null' }
    capability = draft.capability || capability
  }

  const CONTEXT = `Change "${c}". Artifacts: proposal .solo/spec/changes/${c}/proposal.md, design .../design.md, tasks .../tasks.md, delta specs under .solo/spec/changes/${c}/specs/`
  const AXES = /ui|screen|visual|component|portal|form/.test(capability) ? [...BASE_AXES, UX_AXIS] : BASE_AXES
  const padDir = `${PAD(c)}/review`
  if (!dryRun) await shell(`review-pad:${c}`, 'Spec', `rm -rf ${padDir} && mkdir -p ${padDir}; echo ok`)

  // 6-axis critics for THIS change run concurrently; across changes this multiplies but the
  // harness concurrency cap throttles it — excess critics queue. Each writes its axis JSON to
  // the change's own scratchpad, so two changes' reviews never touch the same file.
  const summaries = (await parallel(AXES.map((ax) => () =>
    agent([
      `Review OpenSpec change "${c}" on ONE axis: ${ax.title}. Apply ${reviewSkill}. Do NOT modify artifacts. Do NOT run git.`,
      CONTEXT, `Axis: ${ax.brief}`,
      `WRITE findings for THIS axis as a JSON array to "${padDir}/${ax.key}.json" (mkdir -p first). Each: { severity: "Blocker|Required|Nit|FYI", location, problem, suggestion }. [] if clean.`,
      `Return { axis: "${ax.key}", summary, openCount, totalCount }.`,
    ].join('\n'),
      { schema: REVIEW_SUMMARY, label: `critic:${ax.key}:${c}`, phase: 'Spec', agentType: 'general-purpose' }),
  ))).filter(Boolean)

  const selfOpen = summaries.reduce((n, s) => n + (s.openCount || 0), 0)
  const t0 = dryRun ? null : await tallyReview(padDir)
  let openCount = t0 ? t0.open : selfOpen
  let lastValidate = true, revisions = 0

  if (!dryRun) {
    while (openCount > 0 && revisions < maxRevisions) {
      if (reserveHit()) break
      revisions++
      const rev = await agent(
        [
          `Revise change "${c}" to resolve OPEN (Blocker/Required) spec findings. Apply ${reviewSkill}. ${CONTEXT}. Do NOT run git.`,
          `1. Read every "${padDir}/*.json". 2. Fix EVERY Blocker/Required by editing ONLY the change artifacts. 3. Rewrite each "${padDir}/<axis>.json" keeping only unresolved findings. 4. solo-spec validate "${c}" --strict --no-interactive.`,
          `Return { applied, validatePass, remainingOpen, notes }.`,
        ].join('\n'),
        { schema: REVISE_SUMMARY, label: `revise:${revisions}:${c}`, phase: 'Spec', agentType: 'general-purpose' },
      )
      if (!rev) break
      lastValidate = rev.validatePass
      const t = await tallyReview(padDir)
      openCount = t ? t.open : (rev.remainingOpen || 0)
    }
  }

  const verdict = openCount === 0 ? 'approve' : 'revise'
  await agent(
    [
      `Write the spec-review report to ".solo/spec/changes/${c}/review/REVIEW.md" (Bash/Write, mkdir -p). Do NOT run git.`,
      `Read per-axis findings under "${padDir}/*.json". Header: "# Spec review — ${c} (${date})" then "Verdict: ${verdict.toUpperCase()}", axes, revisions (${revisions}), validate: ${lastValidate ? 'pass' : 'NOT passing'}.`,
      `Then "## Findings": one bullet per finding grouped by axis, or "_Clean._". Return { ok: true }.`,
    ].join('\n'),
    { schema: OK, label: `report:${c}`, phase: 'Spec', agentType: 'general-purpose' },
  )
  return { verdict, capability, openCount, revisions }
}

// ---------------------------------------------------------------- CONTRACT sync (SERIALIZED single-writer)
async function syncContract(c) {
  return gitLock(async () => {
    const res = await agent(
      [
        `Make change "${c}"'s contract law: merge its delta specs into the canonical spec tree. You are on "${base}". Bash + ${SKILL('solo-sync-specs')}.`,
        `1. For EACH capability dir D under .solo/spec/changes/${c}/specs/, merge D/spec.md into .solo/spec/specs/D/spec.md (create with Purpose+Requirements if missing; else apply ADDED/MODIFIED/REMOVED/RENAMED). Idempotent.`,
        `2. solo-spec validate "${c}" --strict --no-interactive (must pass).`,
        `3. git add .solo/spec/changes/${c} .solo/spec/specs && (git diff --cached --quiet || git commit -m "spec(${c}): sync contract to canonical [ship: skip ci]" --no-verify).`,
        `Return { ok: true } iff every canonical spec for this change exists and validate passed; else { ok: false, notes }.`,
      ].join('\n'),
      { schema: OK, label: `contract:${c}`, phase: 'Contract', agentType: 'general-purpose' },
    )
    return !!(res && res.ok)
  })
}

// ---------------------------------------------------------------- SHIP (parallel, per-change WORKTREE)
// Implements the change inside its OWN worktree on branch feat/<c>, leaving a ready-to-merge branch.
// No merge to base here — that is the serialized mergeToBase() critical section.
async function shipInWorktree(c, capability) {
  let ready = false, codeRev = 0, prevSig = '', lastStage = '', lastReason = '', commits = 0
  const branch = `feat/${c}`

  while (!ready && codeRev <= maxCodeRevisions) {
    if (reserveHit()) break
    const escalate = codeRev >= 1 && `${lastStage}|${lastReason}` === prevSig
    const sc = await agent(
      [
        `Implement OpenSpec change "${c}" end-to-end on branch "${branch}", TDD, leaving a clean ready-to-merge branch. You are in an ISOLATED git worktree — commit to "${branch}" (create it from ${base} if absent). Do NOT touch ${base}; do NOT merge; do NOT push.`,
        `Apply skills: ${SKILL('incremental-implementation')}, ${SKILL('test-driven-development')}, ${SKILL('code-review-and-quality')}, ${SKILL('security-and-hardening')}, ${SKILL('debugging-and-error-recovery')}.`,
        `1. Ensure branch: git rev-parse --verify ${branch} 2>/dev/null || git checkout -b ${branch} ${base}; git checkout ${branch}.`,
        `2. Plan: if .handoff/${c}/plan.json is missing, break the change into a few test-first units (tests first, then code) grounded in .solo/spec/changes/${c}/specs/**/spec.md and tasks.md.`,
        `3. For EACH unit: write the failing test (Red), implement the real behavior to green (Green), commit "feat(${c}): <unit> [ship: skip ci]" --no-verify. Never special-case a value just to pass a test.`,
        escalate
          ? `4. NOTE: a prior attempt stalled at "${lastStage}" (${lastReason}). Incremental patching failed — REWRITE the offending code from scratch to satisfy the SPEC + TESTS (spec+tests are authoritative, current impl is NOT).`
          : `4. Fix any failing gate until green.`,
        `5. Verify: bash scripts/ci-free-gates.sh 2>&1 | tail -40 must pass (uv sync → leakage → ruff → mypy → pytest). Self-review the diff for correctness/security/quality and fix every Blocker/Required.`,
        `6. Leave the tree CLEAN on ${branch} with all work committed. Return { ready: true, branch: "${branch}", commits: <n>, stage: "done" } iff gates pass and tree clean; else { ready:false, branch:"${branch}", stage, notes }.`,
      ].join('\n'),
      { schema: SHIP, label: `ship:${codeRev}${escalate ? ':rewrite' : ''}:${c}`, phase: 'Ship', agentType: 'general-purpose', effort: 'high', isolation: 'worktree' },
    )
    commits = (sc && sc.commits) || commits
    if (sc && sc.ready) { ready = true; break }
    lastStage = sc ? (sc.stage || 'null') : 'null'; lastReason = sc ? (sc.notes || '') : 'ship agent null'
    prevSig = `${lastStage}|${lastReason}`
    codeRev++
    log(`ship:${c}: not ready (${lastStage}${lastReason ? ` — ${lastReason}` : ''})${codeRev <= maxCodeRevisions ? ' — retry' : ''}`)
  }
  return { ready, branch, commits, notes: ready ? 'ready to merge' : `stopped at ${lastStage}${lastReason ? `: ${lastReason}` : ''}` }
}

// ---------------------------------------------------------------- MERGE to base + regression (SERIALIZED)
async function mergeToBase(c, branch) {
  return gitLock(async () => {
    const res = await agent(
      [
        `Merge the ready feature branch "${branch}" for change "${c}" into "${base}", then archive. You are on the MAIN checkout. Bash. Apply ${SKILL('git-workflow-and-versioning')}.`,
        `1. Rebase the branch onto the latest base so the merge is a clean fast-forward: git fetch . 2>/dev/null; git checkout ${branch} && git rebase ${base}. Resolve any conflict in favour of the branch's intended behavior (the branch's tests are the source of truth); keep the tree green.`,
        `2. Merge (squash) into base: git checkout ${base} && git merge --squash ${branch} && git commit -m "feat(${c}): ship [ship: skip ci]" --no-verify.`,
        `3. Regression: bash scripts/ci-free-gates.sh 2>&1 | tail -30 — every gate must pass. If any fails, do NOT force it: return { ok:false, notes:"regression: <gate>" } and leave ${base} for triage (do not revert; the next run resumes).`,
        `4. Archive: solo-spec archive "${c}" -y 2>&1; git add -A && (git diff --cached --quiet || git commit -m "chore(${c}): archive [ship: skip ci]" --no-verify).`,
        `5. git branch -D ${branch} 2>/dev/null || true; git worktree prune 2>/dev/null || true.`,
        `Return { ok: true } iff merged, gates green, and .solo/spec/changes/archive/*-${c} exists; else { ok:false, notes }.`,
      ].join('\n'),
      { schema: OK, label: `merge:${c}`, phase: 'Merge', agentType: 'general-purpose', effort: 'high' },
    )
    return !!(res && res.ok)
  })
}

async function regression(c) {
  if (!regressionGate || dryRun) return true
  return gitLock(async () => {
    const res = await agent(
      `You are on "${base}" after shipping "${c}". Verify the WHOLE app is green: git checkout ${base} 2>/dev/null; bash scripts/ci-free-gates.sh 2>&1 | tail -40. Report only; do NOT modify code. Return { ok:true } iff every stage passed, else { ok:false, notes }.`,
      { schema: OK, label: `regression:${c}`, phase: 'Regression', agentType: 'general-purpose' },
    )
    const pass = !!(res && res.ok)
    if (!pass) log(`⚠ REGRESSION after ${c}: ${res ? res.notes : 'no result'}`)
    return pass
  })
}

// ---------------------------------------------------------------- PO acceptance (read-only; safe parallel)
async function poAccept(c) {
  if (!poGate || dryRun) return { verdict: 'accept', revisions: 0 }
  const po = await agent(
    [
      `Act as the PRODUCT OWNER doing acceptance review of shipped feature "${c}". Compare DELIVERED EVIDENCE vs the PRODUCT PERSPECTIVE. Bash (read-only).`,
      `PERSPECTIVE: read .solo/spec/changes/archive/*-${c}/proposal.md (What/Why) + delta spec scenarios; cross-check .solo/spec/PROJECT_BRIEF.md if present.`,
      `EVIDENCE: git --no-pager log --oneline -6; the added tests really exercise behavior; bash scripts/ci-free-gates.sh 2>&1 | tail -10.`,
      `Return verdict "accept" | "revise" (concrete feedback) | "reject"; feedback = actionable items.`,
    ].join('\n'),
    { schema: PO, label: `po:${c}`, phase: 'PO-gate', agentType: 'general-purpose' },
  )
  if (!po) return { verdict: 'unverified', revisions: 0 }
  return { verdict: po.verdict, revisions: 0, feedback: po.feedback }
}

// ---------------------------------------------------------------- milestone exit-gate (barrier)
async function milestoneExitGate(m) {
  if (!milestoneGate || dryRun || !m) return { verdict: 'accept' }
  const res = await agent(
    [
      `Act as PRODUCT OWNER performing the go/no-go EXIT-GATE for milestone "${m}". Bash (read-only + you MAY run evals/tests).`,
      `Read the ${m} exit gate from docs/engineering/03-poc-plan.md and/or .solo/spec/PROJECT_BRIEF.md. Gather which of ${m}'s changes are archived; run the relevant gates/evals (bash scripts/ci-free-gates.sh).`,
      `Return verdict "accept" | "revise" (concrete feedback) | "not-verifiable"; feedback, evidence, notes.`,
    ].join('\n'),
    { schema: PO, label: `milestone:${m}`, phase: 'Milestone-gate', agentType: 'general-purpose' },
  )
  return res || { verdict: 'not-verifiable' }
}

// ============================================================================ MAIN
const results = []
const record = (r) => results.push(r)

// ---- Self-heal any crashed prior run ----
if (!dryRun) {
  await shell('heal', 'Discover',
    `git merge --abort 2>/dev/null; git rebase --abort 2>/dev/null; git checkout ${base} 2>/dev/null; ` +
    `git worktree prune 2>/dev/null; ` +
    `git for-each-ref --format='%(refname:short)' refs/heads/feat 2>/dev/null | while read b; do ` +
    `c=$(echo "$b" | sed 's#^feat/##'); if ls -d .solo/spec/changes/archive/*-"$c" >/dev/null 2>&1; then git branch -D "$b" 2>/dev/null; fi; done; ` +
    `echo "healed → on $(git branch --show-current 2>/dev/null)"`)
}

// ---- Discover active changes ----
phase('Discover')
let all = only
if (!all) {
  const disc = await agent(
    `List all active OpenSpec changes (exclude archive), ascending numeric order: ls -1d .solo/spec/changes/c[0-9]* 2>/dev/null | sed 's|.solo/spec/changes/||' | sort. Return { changes: [...] }.`,
    { schema: { type: 'object', additionalProperties: false, required: ['changes'], properties: { changes: { type: 'array', items: { type: 'string' } } } }, label: 'discover', phase: 'Discover', agentType: 'general-purpose' },
  )
  all = (disc && disc.changes) || []
}
if (!all.length) throw new Error('No active changes under .solo/spec/changes/')
if (startFrom) { const i = all.indexOf(startFrom); if (i >= 0) all = all.slice(i) }
if (all.length > maxChanges) all = all.slice(0, maxChanges)
log(`Fleet: ${mode} mode — ${all.length} change(s); specBatch=${specBatch} shipBatch=${shipBatch} (harness caps concurrent agents at min(16,cores-2))`)

// ---- Assess ALL changes in parallel ----
phase('Assess')
const states = {}
;(await parallel(all.map((c) => () => assessChange(c).then((st) => ({ c, st }))))).filter(Boolean)
  .forEach(({ c, st }) => { if (st) states[c] = st })
const active = all.filter((c) => states[c] && !states[c].archived && states[c].exists && states[c].hasProposal)
for (const c of all) {
  const st = states[c]
  if (!st) record({ change: c, stage: 'assess-failed', ok: false })
  else if (st.archived) record({ change: c, stage: 'archived', ok: true, milestone: st.milestone || '' })
  else if (!st.exists || !st.hasProposal) record({ change: c, stage: 'no-proposal', ok: false, milestone: st.milestone || '' })
}

// ---- Group into ordered milestone waves ----
const milestones = []
for (const c of active) { const m = states[c].milestone || '(none)'; let g = milestones.find((x) => x.m === m); if (!g) { g = { m, changes: [] }; milestones.push(g) } g.changes.push(c) }
// stable order: milestones already appear in numeric-change order; keep as discovered.

// done-signals for cross-change dependency gating (pre-resolve anything already shipped/archived)
const done = {}
for (const c of all) { done[c] = deferred(); if (states[c] && states[c].archived) done[c].resolve(true) }

let HALTED = false
const milestoneVerdicts = []

// ---- Process each milestone wave; barrier between waves via exit-gate ----
for (let w = 0; w < milestones.length; w++) {
  if (HALTED) break
  const { m, changes } = milestones[w]
  if (w > 0) {
    const prev = milestones[w - 1].m
    const mg = await milestoneExitGate(prev)
    milestoneVerdicts.push({ milestone: prev, verdict: mg.verdict, feedback: mg.feedback || [] })
    log(`Milestone ${prev}: exit-gate ${mg.verdict}`)
    if (mg.verdict === 'revise') { HALTED = true; log(`HALT: milestone ${prev} exit gate not met`); changes.forEach((c) => record({ change: c, stage: 'blocked-milestone', ok: false, milestone: m })); break }
  }
  log(`── Wave ${w + 1}/${milestones.length}: milestone ${m} — ${changes.length} change(s) in parallel ──`)

  // The whole wave runs concurrently. Each change: SPEC (parallel-safe) → await upstream deps →
  // CONTRACT (serialized) → SHIP in worktree (parallel) → MERGE (serialized) → PO. Cross-change
  // deps are honored by awaiting upstream done-signals before the ship/merge; spec runs regardless.
  const runChange = async (c, batchSet) => {
    const st = states[c]
    try {
      // 1. SPEC (no git; fully parallel across the wave)
      let capability = st.capability || ''
      if (mode !== 'skip-spec') {
        const spec = await specStage(c, st)
        capability = spec.capability || capability
        if (spec.openCount === -1) { done[c].resolve(false); return { change: c, stage: 'draft-failed', ok: false, milestone: m, reason: spec.fail } }
        if (spec.verdict !== 'approve') { done[c].resolve(false); return { change: c, stage: 'spec-revise', ok: false, verdict: 'revise', milestone: m, reason: `${spec.openCount} open finding(s)` } }
        if (mode === 'spec') { done[c].resolve(true); return { change: c, stage: 'spec-approved', ok: true, verdict: 'approve', milestone: m } }
      }
      if (dryRun) { done[c].resolve(true); return { change: c, stage: 'spec-approved(dry)', ok: true, milestone: m } }

      // 2. Dependency gate — ship only after upstreams are archived. To avoid deadlocking the batch
      //    barrier we only AWAIT upstreams that are concurrently running in THIS batch; an upstream
      //    outside the batch is usable only if already settled(true) — otherwise defer to a re-run.
      const upstreams = (st.depsUnmet || []).filter((d) => done[d])
      const awaitable = upstreams.filter((d) => batchSet.has(d) && !done[d].settled)
      const external = upstreams.filter((d) => !awaitable.includes(d))
      const externalUnmet = external.filter((d) => !(done[d].settled && done[d].value === true))
      if (externalUnmet.length && !st.specMerged) { done[c].resolve(false); return { change: c, stage: 'deferred', ok: false, milestone: m, reason: `unmet deps: ${externalUnmet.join(', ')}` } }
      if (awaitable.length) {
        log(`${c}: awaiting upstream(s) ${awaitable.join(', ')} before ship`)
        const okUps = await Promise.all(awaitable.map((d) => done[d].promise))
        if (okUps.some((x) => x === false)) { done[c].resolve(false); return { change: c, stage: 'deferred', ok: false, milestone: m, reason: `upstream failed: ${awaitable.join(', ')}` } }
      }

      // 3. CONTRACT sync (serialized)
      if (!st.specMerged) { const ok = await syncContract(c); if (!ok) { done[c].resolve(false); return { change: c, stage: 'contract-failed', ok: false, milestone: m } } }

      // 4. SHIP in isolated worktree (parallel)
      const ship = await shipInWorktree(c, capability)
      if (!ship.ready) { done[c].resolve(false); return { change: c, stage: 'ship-failed', ok: false, milestone: m, reason: ship.notes } }

      // 5. MERGE to base + regression (serialized)
      const merged = await mergeToBase(c, ship.branch)
      if (!merged) { done[c].resolve(false); return { change: c, stage: 'merge-failed', ok: false, milestone: m, reason: 'merge/regression failed', commits: ship.commits } }
      const regPass = await regression(c)

      // 6. PO acceptance
      const po = await poAccept(c)
      done[c].resolve(true)
      return { change: c, stage: 'done', ok: true, verdict: 'approve', milestone: m, commits: ship.commits, regressionPass: regPass, poVerdict: po.verdict }
    } catch (e) {
      done[c].resolve(false)
      log(`${c}: fatal — ${e.message}`)
      return { change: c, stage: 'error', ok: false, milestone: m, reason: e.message }
    }
  }

  // Submit the wave in batches so a huge backlog doesn't build an unbounded promise set;
  // within a batch everything is concurrent (throttled by the harness agent cap).
  for (let i = 0; i < changes.length; i += shipBatch) {
    if (reserveHit()) { log('budget reserve — stopping wave'); changes.slice(i).forEach((c) => { record({ change: c, stage: 'skipped-budget', ok: false, milestone: m }); done[c] && done[c].resolve(false) }); break }
    const batch = changes.slice(i, i + shipBatch)
    const batchSet = new Set(batch)
    ;(await parallel(batch.map((c) => () => runChange(c, batchSet)))).filter(Boolean).forEach(record)
  }
}

// ---- Final milestone gate (last wave) ----
if (!HALTED && milestones.length) {
  const last = milestones[milestones.length - 1].m
  const mg = await milestoneExitGate(last)
  milestoneVerdicts.push({ milestone: last, verdict: mg.verdict, feedback: mg.feedback || [] })
  log(`Milestone ${last}: exit-gate ${mg.verdict}`)
}

// ---------------------------------------------------------------- Report
const SHIPPED = results.filter((r) => r.stage === 'done').length
const APPROVED = results.filter((r) => r.ok && r.verdict === 'approve' && r.stage !== 'done').length
const DEFERRED = results.filter((r) => r.stage === 'deferred').length
const FAILED = results.filter((r) => !r.ok && r.stage !== 'deferred' && r.stage !== 'archived').length
const poConcerns = results.filter((r) => r.stage === 'done' && r.poVerdict && !['accept', 'not-verifiable'].includes(r.poVerdict)).map((r) => `${r.change} (${r.poVerdict})`)

return {
  stage: HALTED ? 'halted-milestone-gate' : 'fleet-complete',
  ok: FAILED === 0 && !HALTED,
  mode, dryRun,
  concurrency: { specBatch, shipBatch, note: 'real concurrent agents capped at min(16, cores-2) by the harness; batches keep it saturated' },
  summary: { total: all.length, shipped: SHIPPED, specApproved: APPROVED, deferred: DEFERRED, failed: FAILED, poConcerns: poConcerns.length, waves: milestones.length },
  poConcerns,
  milestones: milestoneVerdicts,
  results: results.map((r) => ({ change: r.change, stage: r.stage, ok: r.ok, milestone: r.milestone || '', verdict: r.verdict || 'n/a', commits: r.commits || 0, regressionPass: r.regressionPass, poVerdict: r.poVerdict || 'n/a', reason: r.reason || '' })),
  nextStep:
    HALTED ? 'Milestone exit gate not met — address the PO feedback (milestones[]) and re-run; the fleet resumes.'
    : DEFERRED > 0 ? `${DEFERRED} change(s) deferred on unmet deps — fix upstreams and re-run.`
    : FAILED > 0 ? `${FAILED} change(s) failed — see results[]; re-run to retry (resumable).`
    : 'Backlog shipped in parallel waves.',
}
