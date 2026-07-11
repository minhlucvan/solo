---
tags: []
---
# /solo:brainstorm — Shape an idea (or PRD scope) before committing

Consult these skills before acting:
- .claude/skills/project-discovery/SKILL.md
- .claude/skills/planning-and-task-breakdown/SKILL.md

A focused, think-first step: diverge into real options, then converge on a
recommendation. No code, no heavy docs — just a shaped concept. Delegate to the
`product-owner` subagent.

## Instructions

1. Read `docs/idea.md` and anything in `docs/product/` and `docs/research/`.

2. Pick the target from args (default: `idea`):
   - `idea` — expand the seed: problem, who has it, why now, core value, the
     riskiest assumption to validate first.
   - `prd` — brainstorm PRD scope: what's in, what's explicitly out, the smallest
     valuable first slice.

3. **Diverge, then converge.** Lay out a few genuine options with trade-offs, then
   recommend one and say why. State assumptions explicitly. Don't produce twenty
   options — a handful, then a pick.

4. Capture the outcome:
   - `idea` → `docs/product/brief.md` (and refine `docs/idea.md`)
   - `prd` → a scope outline appended to `docs/product/brief.md` for `/solo:prd`

5. Present the recommendation and the open questions. Suggest next step:
   `/solo:research` (idea) or `/solo:prd` (scope).
