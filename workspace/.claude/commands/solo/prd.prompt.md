---
tags: []
---
# /solo:prd — Author the Product Requirements Document

Consult these skills before acting:
- .claude/skills/project-discovery/SKILL.md
- .claude/skills/spec-driven-development/SKILL.md
- .claude/skills/documentation-and-adrs/SKILL.md

Turn the shaped idea + research into a crisp, testable PRD. Delegate to the
`product-owner` subagent. Product over engineering — push for the thinnest slice
that delivers real user value.

## Instructions

1. Read `docs/product/brief.md`, `docs/idea.md`, and `docs/research/*`.

2. Author `docs/product/prd.md` with:
   - Problem & context
   - Goals and **non-goals**
   - Target users / key personas
   - Key user journeys
   - Functional requirements (numbered, each testable)
   - Success metrics (concrete: numbers, not adjectives)
   - **Explicitly out of scope** — the main defense against over-engineering

3. Author supporting docs:
   - `docs/product/personas.md`
   - `docs/product/user-stories.md` — stories with Given/When/Then acceptance criteria

4. Self-review for testability and minimality: every requirement verifiable, every
   nice-to-have pushed to out-of-scope or a later milestone. Revise until clean.

5. Present the PRD for approval, then suggest next step: `/solo:plan`.
