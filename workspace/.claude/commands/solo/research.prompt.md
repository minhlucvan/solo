---
tags: []
---
# /solo:research — Research the market landscape & technical approach

Consult these skills before acting:
- .claude/skills/project-discovery/SKILL.md
- .claude/skills/spec-driven-development/SKILL.md
- .claude/skills/documentation-and-adrs/SKILL.md

## Instructions

1. Read `docs/idea.md` and `docs/product/brief.md` to understand the goal and
   framing.

2. Delegate to the `researcher` subagent (which uses the `deep-research` skill):
   fan out web searches, fetch sources, and **adversarially verify** load-bearing
   claims. Run two tracks together — market landscape and technical approach.

3. Write structured, cited research to the standard `docs/research/` files:
   - `market-landscape.md` — domain, demand, positioning
   - `competitor-analysis.md` — who else, how, gaps and table stakes
   - `technical-approach.md` — viable approaches + trade-offs + lock-in risk
   - `references.md` — cited sources

4. Call `solo-state enter .solo/state.json research` to mark phase in progress.

5. Present the research summary — findings and the decisions they inform, plus the
   top open questions — to the user for approval.

6. On approval, call `solo-state complete .solo/state.json research --status approved`.
