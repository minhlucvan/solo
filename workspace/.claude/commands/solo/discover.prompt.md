---
tags: []
---
# /solo:discover — Discovery front-end (idea → research → PRD → docs)

Consult these skills before acting:
- .claude/skills/project-discovery/SKILL.md
- .claude/skills/spec-driven-development/SKILL.md
- .claude/skills/documentation-and-adrs/SKILL.md

Turn a raw idea (greenfield) or a new initiative on an existing codebase
(brownfield) into a grounded, written product definition in the standardized
`docs/` tree — ready for `/solo:plan`. Delegate each step to the matching
subagent; run autonomously, stopping only at the two human gates below.

## Instructions

0. **Detect mode.** If `modules/` or a real `src/` already exist → **brownfield**;
   else **greenfield**. Announce which.

1. **Brownfield only — audit first.** Delegate to the `architect` and `researcher`
   subagents to write `docs/audit/{codebase-map,architecture-current,constraints}.md`.
   Use `solo-scout .`, the file tree, and ripgrep. Steps 2–5 are constrained by this.

2. **Brainstorm the idea** — `product-owner` subagent. Shape the seed into a
   concept (problem, users, why-now, core value, riskiest assumption); diverge then
   converge. Write `docs/idea.md` + `docs/product/brief.md`.
   **GATE:** confirm the framing with the user before research.

3. **Research** — `researcher` subagent. Market landscape + technical approach, in
   parallel; adversarially verify; cite. Write `docs/research/*`.

4. **Brainstorm & author the PRD** — `product-owner` subagent. Write
   `docs/product/prd.md` (goals & non-goals, users, journeys, requirements, success
   metrics, explicit out-of-scope) + `personas.md` + `user-stories.md`.
   **GATE:** PRD approval.

5. **Author needed docs** — `architect` subagent. Stand up the
   `docs/engineering/` skeleton (architecture, tech-stack, interfaces/, decisions/)
   enough to hand off. Author only what `/solo:plan` will consume — don't over-produce.

6. Mark research/architect progress via `solo-state`, then report the docs written
   and suggest next step: `/solo:plan`.

## Guardrails
Time-box brainstorming to a few real options. One fact, one home (respect the
`docs/` folder ownership). Discovery ends the moment `/solo:plan` could write a
defensible brief + architecture from these docs — then stop and plan.
