---
tags: []
---
# /solo:research — Deep-research the domain

Consult these skills before acting:
- .claude/skills/spec-driven-development/SKILL.md
- .claude/skills/documentation-and-adrs/SKILL.md

## Instructions

1. Read `docs/idea.md` to understand the project goal.

2. Use the `deep-research` skill to fan-out web searches, fetch sources, and adversarially verify claims about the domain.

3. Write structured research docs to `docs/research/`:
   - `00-domain-overview.md` — domain summary with citations
   - `01-competitor-analysis.md` — competitive landscape
   - `02-technology-assessment.md` — tech stack recommendations
   - `03-architecture-tradeoffs.md` — key architecture decisions

4. Call `solo-state enter .solo/state.json research` to mark phase in progress.

5. Present the research summary to the user for approval.

6. On approval, call `solo-state complete .solo/state.json research --status approved`.
