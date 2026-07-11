export const meta = {
  name: 'pipeline-driver',
  description:
    'Adaptive, autonomous SDLC driver — the full solo flow with no human in the loop. In project mode it runs an adaptive front-end (Explore → Plan → Propose) that synthesizes a doc-grounded PROJECT_BRIEF + ROADMAP from docs/research + docs/engineering and scaffolds only the changes the roadmap still needs, then drives every change through the resumable pipeline (assess → draft → 6-axis spec review + revise → sync contract → plan → implement TDD → local code-review + revise merge gate → merge → regression). A Product-Owner acceptance gate reviews each shipped feature (and each completed milestone) — comparing delivered evidence against the product perspective / milestone exit gate — and feeds actionable feedback back into a bounded fix-forward loop. Dependency-aware, idempotent, budget-aware: re-running resumes where it left off, skips shipped changes, and defers changes whose upstreams have not shipped. A draft→review→revise quality gate is applied at every layer: brief, roadmap, proposal, spec, and code.',
  phases: [
    { title: 'Explore', detail: 'synthesize a doc-grounded PROJECT_BRIEF (product perspective + milestone exit gates), reviewed & revised' },
    { title: 'Plan', detail: 'author ROADMAP.md mapping milestone → capability → change → status → exit-gate, reviewed & revised' },
    { title: 'Propose', detail: 'scaffold only the changes the roadmap needs that do not yet exist, each grounded & reviewed' },
    { title: 'Discover', detail: 'enumerate pending changes in dependency (numeric) order' },
    { title: 'Assess', detail: 'per change: archived? spec approved? contract merged? handoff? deps met? milestone?' },
    { title: 'Draft', detail: 'draft design.md, tasks.md, and delta specs from the proposal' },
    { title: 'Spec-review', detail: '6-axis spec review in parallel' },
    { title: 'Revise', detail: 'fix Blocker/Required spec findings, re-validate' },
    { title: 'Report', detail: 'write review/REVIEW.md + verdict' },
    { title: 'Contract', detail: 'sync delta specs into canonical openspec/specs/ (contract on main)' },
    { title: 'Handoff', detail: 'ship-plan → a few test-first work units under .handoff/' },
    { title: 'Ship', detail: 'ship-code: per-unit Red→Green, resolver gates, local merge + archive' },
    { title: 'Code-revise', detail: 'local code-review + security audit gates the merge; auto-fix + re-ship' },
    { title: 'Regression', detail: 'run scripts/ci-free-gates.sh on main — the whole app stays green' },
    { title: 'PO-gate', detail: 'Product-Owner acceptance: delivered evidence vs product perspective → accept / feedback loop' },
    { title: 'Milestone-gate', detail: 'on milestone completion: verify the exit gate vs the brief; hard-stop with feedback on failure' },
    { title: 'Propose-next', detail: 'backlog exhausted: ideate + scaffold new changes toward the goal' },
  ],
}

// ---------------------------------------------------------------- args
let A = typeof args === 'string' ? JSON.parse(args) : args
A = A || {}
// modes: 'review' (draft+spec review) | 'full' (spec→ship over the backlog) |
//        'plan' (adaptive Explore→Plan→Propose only) | 'project' (plan front-end + full ship + PO gates)
const mode = A.mode || 'full'
const change = A.change                 // single change (optional; omit to process the backlog)
const goal = A.goal ? String(A.goal) : '' // project goal, for propose / auto-propose
const startFrom = A.startFrom || null   // first change to process (numeric order); null = earliest pending
const base = A.base || 'main'           // the line of development the driver ships onto
const date = A.date || '2026-07-10'
const dryRun = !!A.dryRun
const maxRevisions = A.maxRevisions ?? 2         // spec revise loop
const maxCodeRevisions = A.maxCodeRevisions ?? 2 // code review/repair loop around ship-code
const maxDocRevisions = A.maxDocRevisions ?? 2   // brief/roadmap review loop
const maxPoRevisions = A.maxPoRevisions ?? 2     // Product-Owner fix-forward loop
const continueOnFailure = A.continueOnFailure !== false
const regressionGate = A.regressionGate !== false
const poGate = A.poGate !== false                // Product-Owner acceptance gate (per change)
const milestoneGate = A.milestoneGate !== false  // Product-Owner exit-gate on milestone completion
const deepResearch = A.deepResearch === true     // allow web deep-research in Explore (default: doc-grounded only)
const autoPropose = A.autoPropose === true
const maxChanges = A.maxChanges ?? 999
const maxNewProposals = A.maxNewProposals ?? 5
const reserve = A.reserveTokens || 60000

if (change && typeof change !== 'string') throw new Error('change must be a string')
const projectMode = mode === 'project' || mode === 'plan'

// ---------------------------------------------------------------- shared helpers & schemas
const SKILL = (name) => `the \`${name}\` skill (.claude/skills/${name}/SKILL.md)`
const reviewSkill = SKILL('spec-review-and-quality')
const isOpen = (f) => f && (f.severity === 'Blocker' || f.severity === 'Required')
const reserveHit = () => budget && budget.total && budget.remaining() < reserve
// Per-change scratchpad root (git-ignored). Agents dump bulky detail here — findings, logs, state —
// and downstream agents read it back, so the orchestrator context only carries counts + reasoning.
const PAD = (c) => `.pipeline/${c}`

const OK = { type: 'object', additionalProperties: false, required: ['ok'], properties: { ok: { type: 'boolean' }, sha: { type: 'string' }, notes: { type: 'string' } } }
const FINDING = {
  type: 'object', additionalProperties: false, required: ['severity', 'location', 'problem', 'suggestion'],
  properties: { axis: { type: 'string' }, severity: { type: 'string', enum: ['Blocker', 'Required', 'Nit', 'FYI'] }, location: { type: 'string' }, problem: { type: 'string' }, suggestion: { type: 'string' } },
}
const REVIEW = {
  type: 'object', additionalProperties: false, required: ['axis', 'summary', 'findings'],
  properties: { axis: { type: 'string' }, summary: { type: 'string' }, findings: { type: 'array', items: FINDING } },
}
const REVISE = {
  type: 'object', additionalProperties: false, required: ['applied', 'validatePass', 'remaining', 'notes'],
  properties: { applied: { type: 'integer' }, validatePass: { type: 'boolean' }, remaining: { type: 'array', items: FINDING }, notes: { type: 'string' } },
}
// Scratchpad-backed variants: findings live in per-axis JSON files on disk; context carries counts only.
const REVIEW_SUMMARY = {
  type: 'object', additionalProperties: false, required: ['axis', 'summary', 'openCount', 'totalCount'],
  properties: { axis: { type: 'string' }, summary: { type: 'string' }, openCount: { type: 'integer' }, totalCount: { type: 'integer' }, path: { type: 'string' } },
}
const REVISE_SUMMARY = {
  type: 'object', additionalProperties: false, required: ['applied', 'validatePass', 'remainingOpen', 'notes'],
  properties: { applied: { type: 'integer' }, validatePass: { type: 'boolean' }, remainingOpen: { type: 'integer' }, notes: { type: 'string' } },
}
const TALLY = {
  type: 'object', additionalProperties: false, required: ['open', 'total'],
  properties: { open: { type: 'integer' }, total: { type: 'integer' } },
}
const DRAFT = {
  type: 'object', additionalProperties: false, required: ['change', 'designDrafted', 'tasksDrafted', 'specsDrafted'],
  properties: { change: { type: 'string' }, designDrafted: { type: 'boolean' }, tasksDrafted: { type: 'boolean' }, specsDrafted: { type: 'boolean' }, specPaths: { type: 'array', items: { type: 'string' } }, capability: { type: 'string' }, notes: { type: 'string' }, validateStatus: { type: 'string' } },
}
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
// Doc quality-gate review (used for brief & roadmap): a single critic verdict + findings.
const DOCREVIEW = {
  type: 'object', additionalProperties: false, required: ['verdict', 'findings', 'summary'],
  properties: { verdict: { type: 'string', enum: ['approve', 'revise'] }, summary: { type: 'string' },
    findings: { type: 'array', items: { type: 'object', additionalProperties: false, required: ['severity', 'problem', 'suggestion'], properties: { severity: { type: 'string' }, problem: { type: 'string' }, suggestion: { type: 'string' } } } } },
}
// Product-Owner acceptance verdict.
const PO = {
  type: 'object', additionalProperties: false, required: ['verdict', 'feedback'],
  properties: { verdict: { type: 'string', enum: ['accept', 'revise', 'reject', 'not-verifiable'] }, severity: { type: 'string' },
    feedback: { type: 'array', items: { type: 'string' } }, evidence: { type: 'string' }, notes: { type: 'string' } },
}

const BASE_AXES = [
  { key: 'structure', title: 'Structure & validity', brief: 'node solo-spec validate --strict passes; Purpose + Requirements; SHALL/MUST; >=1 Scenario each; ADDED/MODIFIED/REMOVED/RENAMED format. Structural failures are Blockers.' },
  { key: 'clarity', title: 'Clarity & KISS', brief: 'one requirement = one behavior; plain-language bodies; specific requirement names.' },
  { key: 'testability', title: 'Testability', brief: 'every scenario decidable with concrete literals; definite WHEN/THEN; edge/negative scenarios.' },
  { key: 'minimality', title: 'Minimality & YAGNI', brief: 'only in-scope behavior; future options in design.md, not reqs; no requirement that changes no test.' },
  { key: 'consistency', title: 'Consistency & DRY', brief: 'each behavior defined once; consistent glossary; no contradiction with the brief/CLAUDE.md (Blocker).' },
  { key: 'completeness', title: 'Completeness', brief: 'every proposal claim -> req; every req -> scenario + task; every task -> req; design.md records decisions.' },
]
const UX_AXIS = { key: 'ux-consistency', title: 'UX Pattern Consistency', brief: 'for UI changes with a ui.md: screens map to abstract flows; components reuse the design language; states covered.' }

// best-effort bash-only agent returning { ok } (non-fatal).
// These wrap trivial git/test-file mechanics (checkout, branch, commit, file probes) — run them on
// the cheapest model at low effort so the ~15 mechanical shell calls per run stop costing full-model
// tokens. Heavy reasoning stays on the default model in the phase agents below.
async function shell(label, ph, script) {
  try { return await agent(`${script}\nReturn { ok: true } on success, { ok: false, notes } otherwise.`, { schema: OK, label, phase: ph, agentType: 'general-purpose', model: 'haiku', effort: 'low' }) }
  catch (e) { log(`${label}: ${e.message}`); return null }
}

// Ground-truth tally of the review scratchpad — counts Blocker/Required + total across the per-axis
// JSON files ON DISK, so the spec-review gate never trusts a reasoning agent's self-reported integer
// (a critic/revise miscount could otherwise ship an unreviewed change or spin the revise loop). Cheap
// deterministic read; returns null only if the tally agent itself dies, in which case the caller
// falls back to the self-reported count (no worse than before the scratchpad refactor).
async function tallyReview(padDir) {
  try {
    const res = await agent(
      [
        `Count spec-review findings recorded under "${padDir}/". Bash only, READ-ONLY. Each "${padDir}/*.json" is a JSON array of objects with a "severity" field.`,
        `open = number of elements whose severity is "Blocker" or "Required" (case-insensitive) across ALL files.`,
        `total = number of ALL elements across ALL files. A missing/empty/malformed file contributes 0.`,
        `Return { open, total }.`,
      ].join('\n'),
      { schema: TALLY, label: `tally:${padDir.split('/').slice(-2, -1)[0] || padDir}`, phase: 'Spec-review', agentType: 'general-purpose', model: 'haiku', effort: 'low' },
    )
    return res && typeof res.open === 'number' ? res : null
  } catch (e) { log(`tallyReview: ${e.message}`); return null }
}

// Reusable doc quality gate: draft (if a draftPrompt is given) → critic review → revise loop until approve.
async function authorDoc(name, ph, targetPath, draftPrompt, reviewBrief) {
  phase(ph)
  if (draftPrompt) {
    await agent(`${draftPrompt}\nWrite the result to "${targetPath}" (mkdir -p its dir). Return { ok: true }.`,
      { schema: OK, label: `draft:${name}`, phase: ph, agentType: 'general-purpose' })
  }
  let verdict = 'revise', revisions = 0
  while (revisions <= maxDocRevisions) {
    if (reserveHit()) { log(`${name}: budget reserve — stopping doc review`); break }
    const rev = await agent(
      [
        `Review the document "${targetPath}" as a critic. READ-ONLY. Judge it ONLY against these criteria:`,
        reviewBrief,
        `Return verdict "approve" if it fully meets the criteria with no Blocker/Required gap; else "revise" with concrete findings.`,
      ].join('\n'),
      { schema: DOCREVIEW, label: `review:${name}:${revisions}`, phase: ph, agentType: 'general-purpose' },
    )
    if (!rev) break
    if (rev.verdict === 'approve' || dryRun) { verdict = 'approve'; break }
    if (revisions >= maxDocRevisions) { verdict = 'revise'; break }
    revisions++
    const open = (rev.findings || []).filter((f) => /blocker|required/i.test(f.severity || ''))
    const fx = open.length ? open : (rev.findings || [])
    await agent(
      `Revise "${targetPath}" to resolve these review findings. Edit only that file. Stay grounded in the source docs — do NOT invent facts.\n${fx.map((f, i) => `${i + 1}. [${f.severity}] ${f.problem} → ${f.suggestion}`).join('\n')}\nReturn { ok: true }.`,
      { schema: OK, label: `revise:${name}:${revisions}`, phase: ph, agentType: 'general-purpose' },
    )
    log(`${name}: doc revise ${revisions} (${fx.length} finding(s))`)
  }
  log(`${name}: ${verdict} after ${revisions} revision(s)`)
  return { verdict, revisions }
}

// ================================================================ ADAPTIVE FRONT-END (project/plan mode)
async function projectStage() {
  const BRIEF = 'openspec/PROJECT_BRIEF.md'
  const ROADMAP = 'openspec/ROADMAP.md'

  // ---- EXPLORE: synthesize the product perspective from existing docs ----
  const briefExists = (await shell('brief-exists', 'Explore', `test -f ${BRIEF} && echo yes`))
  const draftBrief = [
    `Synthesize a canonical PROJECT_BRIEF for this project that the whole pipeline reasons from. DOC-GROUNDED ONLY — every claim must trace to an existing doc; do NOT invent scope or do web research${deepResearch ? ' unless a gap is explicitly unfillable from the docs, in which case you MAY apply the deep-research skill for that gap' : ''}.`,
    `Read: docs/idea.md, docs/abstract.md, docs/research/README.md + docs/research/0*.md, docs/engineering/README.md, docs/engineering/01-architecture.md, docs/engineering/03-poc-plan.md, docs/engineering/04-evaluation.md.`,
    `Write these sections: "## Mission" (1 para), "## Non-negotiables" (the 4 research invariants: retriever-not-forecaster, point-in-time, calibrated distribution + abstention, calibration-not-accuracy eval), "## Product perspective" (what a good outcome looks like for a user), "## Milestones & exit gates" (a table M0–M4 with Deliverable + Exit gate, verbatim intent from 03-poc-plan.md §2), "## Definition of done" (the headline out-of-sample table from poc-plan §3), "## Out of scope".`,
    briefExists ? `A brief already exists — REFRESH it in place, preserving anything still accurate.` : '',
  ].filter(Boolean).join('\n')
  const briefReview = [
    `- Grounded: every non-negotiable and every milestone exit gate is traceable to docs/research or docs/engineering (no invented scope).`,
    `- Complete: mission, 4 non-negotiables, product perspective, M0–M4 exit gates, definition of done, out-of-scope all present.`,
    `- Consistent: nothing contradicts docs/engineering/03-poc-plan.md or the research invariants.`,
  ].join('\n')
  await authorDoc('brief', 'Explore', BRIEF, draftBrief, briefReview)

  // ---- PLAN: map milestones → capabilities → changes → status → exit-gate ----
  const draftRoadmap = [
    `Author a ROADMAP that bridges the PROJECT_BRIEF's milestones to the concrete OpenSpec change backlog. Use Bash to inspect real state; DOC-GROUNDED.`,
    `Read ${BRIEF} and docs/engineering/03-poc-plan.md. Enumerate the backlog: active = ls -1d openspec/changes/c[0-9]*; shipped = ls -1d openspec/changes/archive/*-c[0-9]*.`,
    `Write a markdown table with columns: Milestone (M0–M4) | Capability | Change id(s) | Status (shipped/active/MISSING) | Exit gate. One row per capability, grouped by milestone in order. A capability the brief/poc-plan calls for but no change covers ⇒ Status = MISSING.`,
    `End with "## Gaps" listing every MISSING capability as a one-line "what to build" grounded in the brief.`,
  ].join('\n')
  const roadmapReview = [
    `- Coverage: every milestone deliverable in the brief maps to at least one change row (or is under ## Gaps).`,
    `- Accuracy: Status matches the repo (shipped rows correspond to archive/ dirs).`,
    `- Ordering: milestones are in M0→M4 order and the implied change dependencies form a DAG (no forward deps).`,
    `- Exit gates: each milestone's exit gate from poc-plan is captured.`,
  ].join('\n')
  const rd = await authorDoc('roadmap', 'Plan', ROADMAP, draftRoadmap, roadmapReview)

  // ---- PROPOSE: scaffold the roadmap's MISSING capabilities as new changes ----
  const newChanges = []
  if (mode === 'project' || (mode === 'plan' && A.scaffold === true)) {
    phase('Propose')
    const gaps = await agent(
      `Read the "## Gaps" section of ${ROADMAP}. Return the list of capabilities with NO change proposal, each a one-line "what to build" grounded in the brief. If none, return []. Return { gaps: [ ... ] }.`,
      { schema: { type: 'object', additionalProperties: false, required: ['gaps'], properties: { gaps: { type: 'array', items: { type: 'string' } } } }, label: 'roadmap-gaps', phase: 'Propose', agentType: 'general-purpose' },
    )
    const list = (gaps && gaps.gaps) || []
    log(`Propose: ${list.length} roadmap gap(s) to scaffold`)
    for (let i = 0; i < list.length && i < maxNewProposals; i++) {
      if (reserveHit()) break
      try { const p = await workflow('propose', { prompt: list[i], date }); if (p && p.ok && p.change) { newChanges.push(p.change); log(`Proposed ${p.change}: ${list[i]}`) } }
      catch (e) { log(`propose gap error: ${e.message}`) }
    }
  }
  log(`Front-end done: roadmap=${rd.verdict}, ${newChanges.length} new change(s)`)
  return { newChanges }
}

// ---------------------------------------------------------------- assess one change's state (resumable)
async function assessChange(c) {
  return agent(
    [
      `Inspect the current state of OpenSpec change "${c}" so a resumable pipeline knows which phases are already done. Use Bash only (read-only). Return JSON.`,
      `- exists: test -d openspec/changes/${c}.`,
      `- archived: ls -d openspec/changes/archive/*-${c} 2>/dev/null | head -1 non-empty ⇒ true.`,
      `- hasProposal: test -f openspec/changes/${c}/proposal.md.`,
      `- hasDeltaSpecs: [ "$(find openspec/changes/${c}/specs -name spec.md 2>/dev/null | wc -l)" -gt 0 ].`,
      `- capability: ls -1 openspec/changes/${c}/specs 2>/dev/null | head -1.`,
      `- milestone: read proposal.md and return the milestone tag it belongs to, matching M followed by a digit (e.g. "M0","M1","M1.5","M2","M3","M4"); "" if none stated.`,
      `- specApproved: grep -qi "Verdict: *APPROVE" openspec/changes/${c}/review/REVIEW.md 2>/dev/null.`,
      `- specMerged: for EVERY capability dir D in openspec/changes/${c}/specs/, canonical openspec/specs/D/spec.md must exist. All exist ⇒ true; no delta specs ⇒ false.`,
      `- handoffExists: test -f .handoff/${c}/plan.json.`,
      `- tasksAllDone: in openspec/changes/${c}/tasks.md, true iff there is at least one checkbox task and NONE are open — i.e. grep -c "\\[ \\]" tasks.md is 0 AND grep -c "\\[x\\]" tasks.md is > 0. (An already-implemented change to finalize-by-archive.) If tasks.md has no "[ ]"/"[x]" checkboxes, false.`,
      `- depsUnmet: read the "## Depends on" section of proposal.md. Extract change ids (c[0-9]{4}) ONLY from text BEFORE the first case-insensitive "unblock" (everything from "Unblocks" on is DOWNSTREAM — ignore it). For each upstream dep id D, MET iff ls -d openspec/changes/archive/*-D-* 2>/dev/null is non-empty. depsUnmet = upstream ids NOT met. No "## Depends on" ⇒ [].`,
      `Return { exists, archived, hasProposal, hasDeltaSpecs, specApproved, specMerged, handoffExists, capability, milestone, depsUnmet, notes }.`,
    ].join('\n'),
    { schema: ASSESS, label: `assess:${c}`, phase: 'Assess', agentType: 'general-purpose' },
  )
}

// ---------------------------------------------------------------- draft + spec review + revise → APPROVE
async function specStage(c, label, st) {
  const specPaths = []
  let capability = st.capability || ''

  if (!st.hasDeltaSpecs) {
    phase('Draft')
    const draft = await agent(
      [
        `Draft OpenSpec artifacts for change "${c}". Use Bash + Write. Change root: openspec/changes/${c}/`,
        `Read proposal.md first (What/Why + "## Depends on"). Then:`,
        dryRun ? `DRY RUN: report what would be drafted. Do NOT write.` : [
          `1. Derive a kebab capability name from the proposal.`,
          `2. design.md: architecture decisions, module boundaries, key interfaces/types, data flow (2-4 paragraphs).`,
          `3. tasks.md: 3-8 numbered tasks (task-N: description). Keep any existing "## Depends on".`,
          `4. specs/<capability>/spec.md: "## ADDED Requirements", each Requirement SHALL/MUST with >=1 "#### Scenario:" using concrete WHEN/THEN literals.`,
          `5. node .claude/workflows/lib/solo-spec.js validate "${c}" --strict --no-interactive`,
        ].join('\n'),
        `Return { change, designDrafted, tasksDrafted, specsDrafted, specPaths, capability, validateStatus }.`,
      ].filter(Boolean).join('\n'),
      { schema: DRAFT, label: `draft:${c}`, phase: 'Draft', agentType: 'general-purpose' },
    )
    if (!draft || !draft.specsDrafted) return { verdict: 'revise', revisions: 0, lastValidate: false, capability, specPaths, openCount: -1, fail: draft ? (draft.notes || 'no specs drafted') : 'draft agent returned null' }
    specPaths.push(...(draft.specPaths || []))
    capability = draft.capability || capability
    log(`${label}: drafted ${specPaths.length} spec(s), validate: ${draft.validateStatus || '?'}`)
  }

  if (st.specApproved) { log(`${label}: spec already APPROVE — skipping review`); return { verdict: 'approve', revisions: 0, lastValidate: true, capability, specPaths, openCount: 0 } }

  const CONTEXT = `Change "${c}". Artifacts: proposal openspec/changes/${c}/proposal.md, design .../design.md, tasks .../tasks.md, delta specs under openspec/changes/${c}/specs/`
  const AXES = /ui|screen|visual|component|portal|form/.test(capability) ? [...BASE_AXES, UX_AXIS] : BASE_AXES
  // Scratchpad: the bulky per-axis findings live on disk (one JSON file per axis), NOT in the
  // orchestrator's context. Critics write them, revise/report READ the folder. The pipeline's
  // context carries only compact counts + summaries — the "detail on disk, reasoning in context" rule.
  const padDir = `${PAD(c)}/review`
  // Clear any stale per-axis files from a prior (resumable) run before the critics write — the
  // scratchpad is git-ignored and persists on disk, so a critic that dies without overwriting could
  // otherwise leave the report/tally reading a previous run's findings.
  if (!dryRun) await shell(`review-pad:${c}`, 'Spec-review', `rm -rf ${padDir} && mkdir -p ${padDir}; echo ok`)

  phase('Spec-review')
  const summaries = (await parallel(AXES.map((ax) => () =>
    agent([
      `Review OpenSpec change "${c}" on ONE axis: ${ax.title}. Apply ${reviewSkill}. Do NOT modify the change artifacts.`,
      CONTEXT,
      `Axis: ${ax.brief}`,
      `WRITE your findings for THIS axis (only) as a JSON array to "${padDir}/${ax.key}.json" (mkdir -p the dir first). Each element: { "severity": "Blocker|Required|Nit|FYI", "location": "...", "problem": "...", "suggestion": "..." }. Write [] if the axis is clean.`,
      `Return ONLY a compact summary: { axis: "${ax.key}", summary, openCount (# Blocker+Required), totalCount }.`,
    ].join('\n'),
      { schema: REVIEW_SUMMARY, label: `critic:${ax.key}:${c}`, phase: 'Spec-review', agentType: 'general-purpose' }),
  ))).filter(Boolean)

  // Gate on the DISK tally (ground truth), falling back to the critics' self-reported sum only if
  // the tally agent itself dies. This decouples the control-flow count from any single agent's math.
  const selfOpen = summaries.reduce((n, s) => n + (s.openCount || 0), 0)
  const selfTotal = summaries.reduce((n, s) => n + (s.totalCount || 0), 0)
  const t0 = dryRun ? null : await tallyReview(padDir)
  let openCount = t0 ? t0.open : selfOpen
  const totalCount = t0 ? t0.total : selfTotal
  let lastValidate = true, revisions = 0
  log(`${label}: ${summaries.length} axes, ${totalCount} finding(s), ${openCount} open (detail → ${padDir}/${t0 ? '' : ', self-reported'})`)

  if (!dryRun) {
    phase('Revise')
    while (openCount > 0 && revisions < maxRevisions) {
      if (reserveHit()) { log(`${label}: budget reserve — stopping spec revise`); break }
      revisions++
      const rev = await agent(
        [
          `Revise change "${c}" to resolve its OPEN (Blocker/Required) spec findings. Apply ${reviewSkill}. ${CONTEXT}`,
          `1. Read every "${padDir}/*.json" — each is an array of findings for one axis.`,
          `2. Fix EVERY Blocker/Required finding by editing ONLY the change artifacts (proposal/design/tasks/specs). Leave Nit/FYI unless trivial.`,
          `3. Rewrite each "${padDir}/<axis>.json" to keep only the findings that REMAIN unresolved.`,
          `4. node .claude/workflows/lib/solo-spec.js validate "${c}" --strict --no-interactive`,
          `Return { applied, validatePass, remainingOpen (# Blocker+Required still open across all axis files), notes }.`,
        ].join('\n'),
        { schema: REVISE_SUMMARY, label: `revise:${revisions}:${c}`, phase: 'Revise', agentType: 'general-purpose' },
      )
      if (!rev) { log(`${label}: spec revise ${revisions} null — stop`); break }
      lastValidate = rev.validatePass
      // Re-tally from disk after the revise rewrote the axis files; trust the file, not remainingOpen.
      const t = await tallyReview(padDir)
      openCount = t ? t.open : (rev.remainingOpen || 0)
      log(`${label}: spec revise ${revisions}: applied ${rev.applied}, validate ${rev.validatePass ? 'pass' : 'FAIL'}, ${openCount} open`)
    }
  }

  phase('Report')
  const verdict = openCount === 0 ? 'approve' : 'revise'
  await agent(
    [
      `Write the spec-review report to "openspec/changes/${c}/review/REVIEW.md". Use Bash/Write (mkdir -p the review dir).`,
      `Read the per-axis findings under "${padDir}/*.json" for the detail (each is a JSON array; the file basename is the axis).`,
      `Header: "# Spec review — ${c} (${date})" then "Verdict: ${verdict.toUpperCase()}", axes (${AXES.map((a) => a.title).join('; ')}), revisions (${revisions}), validate: ${lastValidate ? 'pass' : 'NOT passing'}.`,
      `Then "## Findings": one bullet per finding as "- **<severity>** _(<axis>)_ <location> — <problem> → <suggestion>", grouped by axis. If no findings remain across all files, write "_Clean._".`,
      `Return { ok: true }.`,
    ].join('\n'),
    { schema: OK, label: `report:${c}`, phase: 'Report', agentType: 'general-purpose' },
  )
  log(`${label}: spec verdict=${verdict}, revisions=${revisions}, open=${openCount}`)
  return { verdict, revisions, lastValidate, capability, specPaths, openCount }
}

// ---------------------------------------------------------------- sync delta specs → canonical (contract on main)
async function syncContract(c, label) {
  phase('Contract')
  const res = await agent(
    [
      `Make change "${c}"'s contract law by merging its delta specs into the canonical spec tree. You are on "${base}". Use Bash + ${SKILL('openspec-sync-specs')}.`,
      `1. For EACH capability dir D under openspec/changes/${c}/specs/, merge D/spec.md into openspec/specs/D/spec.md (create with Purpose + Requirements if missing; else apply ADDED/MODIFIED/REMOVED/RENAMED). Idempotent.`,
      `2. node .claude/workflows/lib/solo-spec.js validate "${c}" --strict --no-interactive (must pass).`,
      `3. Commit only if staged: git add openspec/specs && (git diff --cached --quiet || git commit -m "spec(${c}): sync contract to canonical [ship: skip ci]" --no-verify).`,
      `Return { ok: true } iff every canonical openspec/specs/<cap>/spec.md for this change exists and validate passed; else { ok: false, notes }.`,
    ].join('\n'),
    { schema: OK, label: `contract:${c}`, phase: 'Contract', agentType: 'general-purpose' },
  )
  return !!(res && res.ok)
}

// ---------------------------------------------------------------- finalize an already-implemented change by archiving
async function archiveChange(c, label) {
  phase('Ship')
  const res = await agent(
    [
      `Change "${c}" is already implemented (all tasks.md items are done) and its code is on branch "${base}". Finalize it by archiving — do NOT re-implement. Use Bash.`,
      `1. Verify the whole app is green: bash scripts/ci-free-gates.sh 2>&1 | tail -15 — every gate must pass. If any fails, STOP and return { ok: false, notes: "<failing gate>" }.`,
      `2. Archive: node .claude/workflows/lib/solo-spec.js archive "${c}" -y 2>&1 (moves openspec/changes/${c} → openspec/changes/archive/YYYY-MM-DD-${c}).`,
      `3. Commit: git add -A && (git diff --cached --quiet || git commit -m "chore(${c}): archive already-implemented change [ship: skip ci]" --no-verify).`,
      `Return { ok: true } iff gates pass AND openspec/changes/archive/*-${c} now exists; else { ok: false, notes }.`,
    ].join('\n'),
    { schema: OK, label: `archive:${c}`, phase: 'Ship', agentType: 'general-purpose' },
  )
  const ok = !!(res && res.ok)
  log(`${label}: ${ok ? 'archived (already implemented)' : `archive failed: ${res ? res.notes : 'null'}`}`)
  return ok
}

// ---------------------------------------------------------------- ship with local code-review + revise merge gate
async function shipStage(c, label, st) {
  if (!st.specMerged) { if (!(await syncContract(c, label))) return { shipped: false, commits: 0, notes: 'contract sync failed' } }

  // Resume case: the change's code already landed on base (all tasks done) — finalize by archiving,
  // not by re-implementing (ship-plan would write no handoff and ship-code would fail on it).
  if (st.tasksAllDone) {
    const ok = await archiveChange(c, label)
    return { shipped: ok, commits: 0, notes: ok ? 'already implemented — archived' : 'archive of already-implemented change failed' }
  }

  if (!st.handoffExists) {
    phase('Handoff')
    log(`${label}: ship-plan...`)
    try { const sp = await workflow('ship-plan', { change: c, date, local: true }); log(`${label}: handoff ${sp && sp.ok ? `${sp.handoffDir} (${sp.units} unit(s))` : (sp ? sp.stage : 'null')}`) }
    catch (e) { log(`${label}: ship-plan error: ${e.message}`); if (!continueOnFailure) throw e }
  }

  await shell(`branch:${c}`, 'Ship', `git checkout ${base} 2>&1 && git branch -D "feat/${c}" 2>/dev/null; git checkout -b "feat/${c}" ${base} 2>&1`)

  let shipped = false, codeRev = 0, totalCommits = 0, lastStage = '', lastReason = '', prevSig = '', escalatedSig = ''
  while (!shipped && codeRev <= maxCodeRevisions) {
    if (reserveHit()) { log(`${label}: budget reserve — stopping ship loop`); break }
    phase('Ship')
    let sc = null
    try { sc = await workflow('ship-code', { change: c, date, local: true, base, mergeStrategy: 'squash', noPushMain: true, archive: true, skipReview: false, retryBlocked: true, keepBranch: true, reserveTokens: reserve }) }
    catch (e) { log(`${label}: ship-code error: ${e.message}`); lastReason = e.message }

    totalCommits = (sc && sc.commits && sc.commits.length) || totalCommits
    if (sc && sc.ok && sc.stage === 'done') { shipped = true; break }
    // ship-code found all handoff units already done (nothing to merge) — finalize by archiving on base.
    if (sc && sc.ok && sc.stage === 'implement') {
      await shell(`to-base:${c}`, 'Ship', `git checkout ${base} 2>/dev/null; git branch -D "feat/${c}" 2>/dev/null; echo ok`)
      shipped = await archiveChange(c, label); break
    }
    lastStage = sc ? sc.stage : 'null'; lastReason = sc ? (sc.reason || '') : lastReason
    log(`${label}: ship-code stopped at ${lastStage}${lastReason ? ` — ${lastReason}` : ''}`)

    if (sc && sc.stage === 'sync') { await syncContract(c, label); codeRev++; continue }
    if (dryRun) break

    codeRev++
    if (codeRev > maxCodeRevisions) break
    // Circuit breaker against the "3 identical review failures" pathology: a code-revise round that
    // comes back with the SAME stage+reason as the previous round was cosmetic — incremental patching
    // is not moving the needle. Detect the repeat and ESCALATE strategy from patch-in-place to a
    // from-scratch rewrite against the spec + tests (also escalate on the final allowed attempt).
    // Run the fixer at high effort — convergence is what matters here, not token thrift.
    const sig = `${lastStage}|${(lastReason || '').slice(0, 200)}`
    // Terminal guard: we already did a from-scratch rewrite for THIS exact failure and it came back
    // unchanged — another rewrite will not help. Stop now with an actionable reason instead of burning
    // more attempts (matters when maxCodeRevisions is raised beyond the default 2).
    if (escalatedSig && sig === escalatedSig) {
      log(`${label}: ✗ ship-code still failing identically after a rewrite escalation — stopping (needs human)`)
      lastReason = `${lastReason || lastStage} (unresolved after rewrite escalation)`
      break
    }
    const stalled = sig !== '' && sig === prevSig
    prevSig = sig
    const escalate = stalled || codeRev >= maxCodeRevisions
    if (stalled) log(`${label}: ⚠ code-revise stalled on repeated failure (${lastStage}) — escalating to rewrite`)
    phase('Code-revise')
    const incrementalPrompt = [
      `You are on git branch "feat/${c}". ship-code stopped at stage="${lastStage}"${lastReason ? ` (reason: ${lastReason})` : ''} BEFORE merging — the change is NOT on ${base} yet.`,
      `Apply skills: ${SKILL('code-review-and-quality')}, ${SKILL('security-and-hardening')}, ${SKILL('debugging-and-error-recovery')}, ${SKILL('test-driven-development')}.`,
      `1. git --no-pager diff ${base}...HEAD --stat.`,
      `2. bash scripts/ci-free-gates.sh 2>&1 | tail -60 — read failures.`,
      `3. If stage verify/implement: FIX failing gates (ruff, mypy --strict, pytest) in src/ and tests/. Keep assertions meaningful.`,
      `4. If stage review: self-review the diff (correctness, security, quality) and FIX every Blocker/Required issue.`,
      `5. Re-run until green: bash scripts/ci-free-gates.sh.`,
      `6. Commit only if dirty: git add -A && git commit -m "fix(${c}): address gate/review findings [ship: skip ci]" --no-verify.`,
      `7. Leave the tree clean, stay on feat/${c}. Return { ok: true } iff gates pass and tree clean; else { ok: false, notes }.`,
    ].join('\n')
    const rewritePrompt = [
      `You are on git branch "feat/${c}". ship-code keeps failing at stage="${lastStage}"${lastReason ? ` (reason: ${lastReason})` : ''} with the SAME failure — incremental patching is NOT working. CHANGE STRATEGY: rewrite the offending code from scratch so it satisfies the SPEC and its TESTS; stop patching the existing implementation.`,
      `Apply skills: ${SKILL('code-review-and-quality')}, ${SKILL('debugging-and-error-recovery')}, ${SKILL('test-driven-development')}.`,
      `1. Locate the failure: bash scripts/ci-free-gates.sh 2>&1 | tail -80; git --no-pager diff ${base}...HEAD --stat.`,
      `2. Read the source of truth: the delta spec under openspec/changes/${c}/specs/**/spec.md (or the archived copy) AND the failing tests. The spec + tests are authoritative; the current implementation is NOT — do not assume it is close.`,
      `3. Rewrite the offending function(s)/module(s) so behavior matches the spec exactly at the asserted edge cases. Implement the REAL behavior — never special-case a value just to make a test pass. Watch the classic traps: returning a real value where the spec requires NaN/None on insufficient data; applying a scaling/normalization factor the spec never authorized; comparing across ALL history where the spec compares only the latest value; using simple returns where the spec requires log-returns.`,
      `4. Re-run until green: bash scripts/ci-free-gates.sh.`,
      `5. Commit only if dirty: git add -A && git commit -m "fix(${c}): rewrite to satisfy spec after stalled review [ship: skip ci]" --no-verify.`,
      `6. Leave the tree clean, stay on feat/${c}. Return { ok: true } iff gates pass and tree clean; else { ok: false, notes }.`,
    ].join('\n')
    const rev = await agent(escalate ? rewritePrompt : incrementalPrompt, {
      schema: OK, label: `code-revise:${codeRev}${escalate ? ':rewrite' : ''}:${c}`, phase: 'Code-revise', agentType: 'general-purpose', effort: 'high',
    })
    if (!rev || !rev.ok) { log(`${label}: code-revise ${codeRev}${escalate ? ' (rewrite)' : ''} did not converge — stopping`); break }
    if (escalate) escalatedSig = sig // remember we rewrote for this failure — the guard above catches a recurrence
    log(`${label}: code-revise ${codeRev}${escalate ? ' (rewrite)' : ''} applied — re-shipping`)
  }

  if (!shipped) { await shell(`cleanup:${c}`, 'Ship', `git checkout ${base} 2>/dev/null; git branch -D "feat/${c}" 2>/dev/null; echo done`); return { shipped: false, commits: totalCommits, notes: `ship stopped at ${lastStage}${lastReason ? `: ${lastReason}` : ''}` } }
  return { shipped: true, commits: totalCommits, notes: `merged + archived on ${base}` }
}

// ---------------------------------------------------------------- regression gate on main
async function regression(c, label) {
  if (!regressionGate || dryRun) return { pass: true }
  phase('Regression')
  const res = await agent(
    `You are on "${base}" after shipping "${c}". Verify the WHOLE app is still green.\nRun: git checkout ${base} 2>/dev/null; bash scripts/ci-free-gates.sh 2>&1 | tail -40\n(uv sync → leakage tests → ruff check src/ → mypy src/ → pytest). Report only; do NOT modify code.\nReturn { ok: true } iff every stage passed, else { ok: false, notes: "<which gate + tail>" }.`,
    { schema: OK, label: `regression:${c}`, phase: 'Regression', agentType: 'general-purpose' },
  )
  const pass = !!(res && res.ok)
  log(pass ? `${label}: regression gate green` : `${label}: ⚠ REGRESSION after ${c}: ${res ? res.notes : 'no result'}`)
  return { pass, notes: res ? res.notes : '' }
}

// ---------------------------------------------------------------- Product-Owner acceptance gate (per change, feedback loop)
async function poAccept(c, label) {
  if (!poGate || dryRun) return { verdict: 'accept', revisions: 0 }
  let poRev = 0
  while (true) {
    phase('PO-gate')
    const po = await agent(
      [
        `Act as the PRODUCT OWNER doing an acceptance review of the shipped feature "${c}". Compare DELIVERED EVIDENCE against the PRODUCT PERSPECTIVE and return a verdict + actionable feedback. Use Bash (read-only).`,
        `PRODUCT PERSPECTIVE (what this had to achieve): read openspec/changes/archive/*-${c}/proposal.md ("## What"/"## Why") and its delta spec scenarios under openspec/changes/archive/*-${c}/specs/. Cross-check openspec/PROJECT_BRIEF.md (Non-negotiables + Product perspective) if it exists.`,
        `EVIDENCE:`,
        `- What shipped: git --no-pager log --oneline -6; git --no-pager show --stat HEAD | head -50.`,
        `- Tests really exercise the behavior (not trivial): inspect the added tests; read openspec/changes/archive/*-${c}/evidence/ if present.`,
        `- App is green: bash scripts/ci-free-gates.sh 2>&1 | tail -10.`,
        `JUDGE: does the delivered work satisfy the proposal's What/Why and the spec scenarios, honoring the non-negotiables (esp. point-in-time / no leakage)? Is the evidence real? Any product gap or missing acceptance criterion?`,
        `Return verdict: "accept" (meets the perspective), "revise" (fixable gap — give concrete feedback), or "reject" (fundamental miss). feedback = concrete, actionable items.`,
      ].join('\n'),
      { schema: PO, label: `po:${poRev}:${c}`, phase: 'PO-gate', agentType: 'general-purpose' },
    )
    // Fail CLOSED: if the PO agent dies (e.g. session/token limit), do NOT silently accept —
    // mark the acceptance unverified so it surfaces for human/re-review.
    if (!po) { log(`${label}: PO gate could not run — marking UNVERIFIED (fail-closed)`); return { verdict: 'unverified', revisions: poRev, notes: 'po agent returned null (fail-closed)' } }
    if (po.verdict === 'accept' || po.verdict === 'not-verifiable') { log(`${label}: PO ${po.verdict}`); return { verdict: po.verdict, revisions: poRev } }
    log(`${label}: PO ${po.verdict} — ${(po.feedback || []).slice(0, 3).join('; ')}`)
    if (poRev >= maxPoRevisions || reserveHit()) return { verdict: po.verdict, revisions: poRev, feedback: po.feedback }
    poRev++
    const fx = await agent(
      [
        `You are on "${base}". The PRODUCT OWNER did NOT accept the shipped feature "${c}" (verdict ${po.verdict}). Address this feedback by fixing forward on ${base}:`,
        (po.feedback || []).map((f, i) => `${i + 1}. ${f}`).join('\n'),
        `Apply ${SKILL('code-review-and-quality')}, ${SKILL('test-driven-development')}, ${SKILL('debugging-and-error-recovery')}. Add/strengthen tests for any acceptance gap FIRST (Red), then fix. Keep the whole app green: bash scripts/ci-free-gates.sh must pass.`,
        `Commit only if dirty: git add -A && git commit -m "fix(${c}): address product-owner feedback [ship: skip ci]" --no-verify. Leave tree clean.`,
        `Return { ok: true } iff the feedback is addressed and gates pass; else { ok: false, notes }.`,
      ].join('\n'),
      { schema: OK, label: `po-fix:${poRev}:${c}`, phase: 'PO-gate', agentType: 'general-purpose' },
    )
    if (!fx || !fx.ok) { log(`${label}: PO fix ${poRev} did not converge`); return { verdict: po.verdict, revisions: poRev, feedback: po.feedback } }
    log(`${label}: PO fix ${poRev} applied — re-reviewing`)
  }
}

// ---------------------------------------------------------------- milestone exit-gate (Product-Owner, on completion)
async function milestoneExitGate(m) {
  if (!milestoneGate || dryRun || !m) return { verdict: 'accept' }
  phase('Milestone-gate')
  const res = await agent(
    [
      `Act as the PRODUCT OWNER performing the go/no-go EXIT-GATE review for milestone "${m}" of this project. Use Bash (read-only + you MAY run evals/tests).`,
      `The exit gate (the "goal") is in docs/engineering/03-poc-plan.md §2 and mirrored in openspec/PROJECT_BRIEF.md — read the ${m} row and its Exit gate.`,
      `Gather evidence: which of ${m}'s changes are archived (ls openspec/changes/archive); the relevant tests/evals for the gate; run them if runnable (bash scripts/ci-free-gates.sh; any eval/scorecard CLI the milestone introduced).`,
      `DECIDE: "accept" (exit-gate evidence demonstrably holds — e.g. metric beats baseline out-of-sample; PIT tests + leak canary bite), "revise" (verifiable but NOT met — give concrete feedback), or "not-verifiable" (the harness/data to check this gate does not exist yet — advisory, pipeline continues).`,
      `Return { verdict, feedback, evidence, notes }.`,
    ].join('\n'),
    { schema: PO, label: `milestone:${m}`, phase: 'Milestone-gate', agentType: 'general-purpose' },
  )
  return res || { verdict: 'not-verifiable' }
}

// ---------------------------------------------------------------- process one change (resumable state machine)
async function processChange(c, label, preSt) {
  const lbl = label || c
  const st = preSt || await assessChange(c)
  if (!st) return { change: c, stage: 'assess-failed', ok: false, reason: 'assess agent returned null' }
  if (st.archived) { log(`${lbl}: already archived — skip`); return { change: c, stage: 'archived', ok: true, verdict: 'approve', milestone: st.milestone || '' } }
  if (!st.exists && !autoPropose) return { change: c, stage: 'missing', ok: false, reason: 'change dir does not exist' }

  if (!st.hasProposal) {
    if (!autoPropose && !goal) return { change: c, stage: 'no-proposal', ok: false, reason: 'proposal.md missing (pass goal/autoPropose)' }
    phase('Propose')
    try { await workflow('propose', { prompt: goal || `Implement change ${c} toward the project goal`, slug: c.replace(/^c\d+-/, ''), date }); log(`${lbl}: proposed`) }
    catch (e) { log(`${lbl}: propose error: ${e.message}`) }
  }

  if (st.depsUnmet && st.depsUnmet.length && !st.specMerged) {
    log(`${lbl}: deferred — unmet deps: ${st.depsUnmet.join(', ')}`)
    return { change: c, stage: 'deferred', ok: false, reason: `unmet deps: ${st.depsUnmet.join(', ')}`, milestone: st.milestone || '' }
  }

  const spec = await specStage(c, lbl, st)
  if (spec.openCount === -1) return { change: c, stage: 'draft-failed', ok: false, reason: spec.fail, milestone: st.milestone || '' }
  if (spec.verdict !== 'approve') return { change: c, stage: 'spec-revise', ok: false, verdict: 'revise', revisions: spec.revisions, openFindings: spec.openCount, reason: `${spec.openCount} open spec finding(s)`, milestone: st.milestone || '' }

  if (mode !== 'full' && mode !== 'project') return { change: c, stage: 'spec-approved', ok: true, verdict: 'approve', revisions: spec.revisions, milestone: st.milestone || '' }
  if (dryRun) return { change: c, stage: 'spec-approved(dry)', ok: true, verdict: 'approve', revisions: spec.revisions, milestone: st.milestone || '' }

  await shell(`commit-spec:${c}`, 'Contract', `git add -A && (git diff --cached --quiet || git commit -m "spec(${c}): artifacts [ship: skip ci]" --no-verify); echo done`)

  const ship = await shipStage(c, lbl, { ...st, capability: spec.capability })
  if (!ship.shipped) { if (!continueOnFailure) throw new Error(`${c}: ${ship.notes}`); return { change: c, stage: 'ship-failed', ok: false, verdict: 'approve', revisions: spec.revisions, reason: ship.notes, milestone: st.milestone || '' } }

  const reg = await regression(c, lbl)
  const po = await poAccept(c, lbl)
  await shell(`checkout:${c}`, 'Regression', `git checkout ${base} 2>/dev/null; echo on-${base}`)

  return {
    change: c, stage: 'done', ok: true, verdict: 'approve',
    revisions: spec.revisions, commits: ship.commits,
    regressionPass: reg.pass, poVerdict: po.verdict, poRevisions: po.revisions,
    milestone: st.milestone || '', notes: ship.notes,
  }
}

// ================================================================ Main
const results = []
var SHIPPED = 0, APPROVED = 0, FAILED = 0, DEFERRED = 0, SKIPPED = 0, TOTAL = 0, HALTED = false
const milestoneVerdicts = []

function record(r) {
  results.push(r)
  if (r.stage === 'done') SHIPPED++
  else if (r.stage === 'archived') SKIPPED++
  else if (r.stage === 'deferred') DEFERRED++
  else if (r.ok && r.verdict === 'approve') APPROVED++
  else FAILED++
}

// ---- Self-heal from any prior crashed run (e.g. a mid-ship session/token limit) ----
// Abort an interrupted merge/rebase, drop back onto base, and prune feat branches whose
// change is already archived (safe: their work already landed). Leaves in-progress branches.
if (!dryRun) {
  await shell('heal', 'Discover',
    `git merge --abort 2>/dev/null; git rebase --abort 2>/dev/null; git checkout ${base} 2>/dev/null; ` +
    `git for-each-ref --format='%(refname:short)' refs/heads/feat 2>/dev/null | while read b; do ` +
    `c=$(echo "$b" | sed 's#^feat/##'); if ls -d openspec/changes/archive/*-"$c" >/dev/null 2>&1; then git branch -D "$b" 2>/dev/null; fi; done; ` +
    `echo "healed → on $(git branch --show-current 2>/dev/null)"`)
}

// ---- Adaptive front-end (project/plan modes) ----
let frontEnd = { newChanges: [] }
if (projectMode && !change) {
  frontEnd = await projectStage()
  await shell('commit-frontend', 'Plan', `git add openspec/PROJECT_BRIEF.md openspec/ROADMAP.md openspec/changes 2>/dev/null; (git diff --cached --quiet || git commit -m "docs(pipeline): refresh project brief + roadmap [ship: skip ci]" --no-verify); echo done`)
  if (mode === 'plan') {
    return { stage: 'plan-complete', ok: true, mode, newChanges: frontEnd.newChanges,
      nextStep: `Brief + roadmap authored; ${frontEnd.newChanges.length} new change(s) scaffolded. Re-run with mode:"project" to ship the backlog with PO gates.` }
  }
}

if (change) {
  log(`Pipeline: ${mode} mode — single change ${change}`)
  record(await processChange(change)); TOTAL = 1
} else {
  phase('Discover')
  const disc = await agent(
    `List all active OpenSpec changes (exclude archive), ascending numeric order. Bash: ls -1d openspec/changes/c[0-9]* 2>/dev/null | sed 's|openspec/changes/||' | sort\nReturn { changes: [...strings] }.`,
    { schema: { type: 'object', additionalProperties: false, required: ['changes'], properties: { changes: { type: 'array', items: { type: 'string' } } } }, label: 'discover-changes', phase: 'Discover', agentType: 'general-purpose' },
  )
  let all = (disc && disc.changes) || []
  if (!all.length) throw new Error('No active changes found under openspec/changes/')
  if (startFrom) { const i = all.indexOf(startFrom); if (i < 0) throw new Error(`startFrom "${startFrom}" not found`); all = all.slice(i) }
  if (all.length > maxChanges) all = all.slice(0, maxChanges)
  TOTAL = all.length
  log(`Pipeline: ${mode} mode — ${all.length} change(s)${startFrom ? ` from ${startFrom}` : ''}`)

  let curMilestone = null
  for (let i = 0; i < all.length; i++) {
    const c = all[i]
    const label = `[${i + 1}/${all.length}] ${c}`
    if (reserveHit()) { log(`${label}: budget reserve — stopping`); SKIPPED += all.length - i; break }

    // Assess first so we know this change's milestone, then gate the PREVIOUS milestone's
    // exit BEFORE starting the first change of a new milestone ("gate before proceeding").
    const st = await assessChange(c)
    const m = st ? (st.milestone || '') : ''
    if ((mode === 'project' || milestoneGate) && !dryRun && curMilestone && m && m !== curMilestone) {
      const mg = await milestoneExitGate(curMilestone)
      milestoneVerdicts.push({ milestone: curMilestone, verdict: mg.verdict, feedback: mg.feedback || [] })
      log(`Milestone ${curMilestone}: PO exit-gate ${mg.verdict}`)
      if (mg.verdict === 'revise') { HALTED = true; log(`HALT: milestone ${curMilestone} exit gate not met — ${(mg.feedback || []).slice(0, 3).join('; ')}`); break }
    }
    if (m) curMilestone = m

    log(`${label}: starting`)
    let r
    try { r = await processChange(c, label, st) }
    catch (e) { log(`${label}: fatal — ${e.message}`); r = { change: c, stage: 'error', ok: false, reason: e.message } }
    record(r)
    if (!r.ok && !continueOnFailure) break
  }

  // Final milestone gate (last milestone in the run).
  if (!HALTED && (mode === 'project' || milestoneGate) && !dryRun && curMilestone) {
    const mg = await milestoneExitGate(curMilestone)
    milestoneVerdicts.push({ milestone: curMilestone, verdict: mg.verdict, feedback: mg.feedback || [] })
    log(`Milestone ${curMilestone}: PO exit-gate ${mg.verdict}`)
  }

  // Backlog exhausted → optionally auto-propose new changes toward the goal.
  if (autoPropose && (mode === 'full' || mode === 'project') && !dryRun && !reserveHit() && !HALTED && FAILED === 0 && DEFERRED === 0) {
    phase('Propose-next')
    const idea = await agent(
      `The known OpenSpec backlog is fully shipped. Decide whether NEW changes are warranted toward the project goal${goal ? `: ${goal}` : ' (read README.md, openspec/PROJECT_BRIEF.md, openspec/ROADMAP.md, openspec/specs/)'}. Identify concrete, valuable, in-scope gaps — do NOT invent scope. Propose up to ${maxNewProposals} new changes as one-line "what to build"; none if the app is complete.\nReturn { proposals: [ ... ] }.`,
      { schema: { type: 'object', additionalProperties: false, required: ['proposals'], properties: { proposals: { type: 'array', items: { type: 'string' } } } }, label: 'ideate-next', phase: 'Propose-next', agentType: 'general-purpose' },
    )
    const proposals = (idea && idea.proposals) || []
    log(`Propose-next: ${proposals.length} new change(s)`)
    for (let j = 0; j < proposals.length && j < maxNewProposals; j++) {
      if (reserveHit()) break
      try { const p = await workflow('propose', { prompt: proposals[j], date }); if (p && p.ok && p.change) { log(`Auto-proposed ${p.change}`); record(await processChange(p.change, `[new] ${p.change}`)); TOTAL++ } }
      catch (e) { log(`auto-propose error: ${e.message}`) }
    }
  }
}

// ---------------------------------------------------------------- Final report
// Shipped changes whose Product-Owner gate did NOT cleanly accept (fail-closed surfacing).
const poConcerns = results.filter((r) => r.stage === 'done' && r.poVerdict && !['accept', 'not-verifiable', 'n/a'].includes(r.poVerdict)).map((r) => `${r.change} (${r.poVerdict})`)
// Critical-path surfacing: aggregate deferred changes by the upstream(s) that block them, so the
// report names the exact upstream to fix first instead of a silent "N deferred". Ranked by fan-out.
const blockerMap = {}
for (const r of results.filter((x) => x.stage === 'deferred')) {
  for (const d of String(r.reason || '').replace(/^unmet deps:\s*/i, '').split(/,\s*/).filter(Boolean)) {
    (blockerMap[d] = blockerMap[d] || []).push(r.change)
  }
}
const blockers = Object.keys(blockerMap)
  .map((dep) => ({ upstream: dep, blocks: blockerMap[dep].length, blocked: blockerMap[dep] }))
  .sort((a, b) => b.blocks - a.blocks)
const topBlockers = blockers.slice(0, 3).map((b) => `${b.upstream} → unblocks ${b.blocks}`).join('; ')
return {
  stage: HALTED ? 'halted-milestone-gate' : 'pipeline-complete',
  ok: FAILED === 0 && !HALTED,
  mode, dryRun,
  summary: { total: TOTAL, shipped: SHIPPED, specApproved: APPROVED, deferred: DEFERRED, alreadyDone: SKIPPED, failed: FAILED, poConcerns: poConcerns.length },
  poConcerns,
  blockers,
  milestones: milestoneVerdicts,
  newChanges: frontEnd.newChanges,
  results: results.map((r) => ({
    change: r.change, stage: r.stage, ok: r.ok, milestone: r.milestone || '',
    verdict: r.verdict || 'n/a', revisions: r.revisions || 0, commits: r.commits || 0,
    regressionPass: r.regressionPass, poVerdict: r.poVerdict || 'n/a',
    reason: r.reason || '', notes: r.notes || '',
  })),
  nextStep:
    HALTED ? `Milestone exit gate not met — see milestones[]. Address the PO feedback, then re-run (the driver resumes).`
    : DEFERRED > 0 ? `${DEFERRED} change(s) deferred on unmet deps. Critical path — fix these upstreams first: ${topBlockers || 'see results[]'}. Then re-run (the driver resumes).`
    : FAILED > 0 ? `${FAILED} change(s) failed — inspect results and re-run (resumes from where each left off).`
    : mode === 'review' ? `Spec review done. Re-run with mode:"project" to ship end-to-end with PO gates.`
    : poConcerns.length ? `${SHIPPED} shipped, but ${poConcerns.length} did NOT cleanly pass the Product-Owner gate (${poConcerns.join(', ')}) — review these.`
    : `All ${TOTAL} change(s) processed; ${SHIPPED} shipped this run.`,
}
