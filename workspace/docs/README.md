# docs/ — Standard Structure

This project uses the standard Solo documentation layout so agents and humans
always know where a fact lives. Each folder maps to a role on the team.

```
docs/
├── idea.md                     # the seed idea (one paragraph)
│
├── product/                    # Product Owner — the WHAT & WHY
│   ├── brief.md                # vision, problem, target users, value proposition
│   ├── prd.md                  # product requirements document
│   ├── personas.md             # who we're building for
│   └── user-stories.md         # stories + Given/When/Then acceptance criteria
│
├── research/                   # Researcher — the LANDSCAPE
│   ├── market-landscape.md
│   ├── competitor-analysis.md
│   ├── technical-approach.md
│   └── references.md
│
├── engineering/                # Architect — the HOW (system level)
│   ├── architecture.md
│   ├── tech-stack.md
│   ├── interfaces/             # interface contracts (source of truth)
│   └── decisions/              # ADRs
│
└── audit/                      # Brownfield only — current-state of an existing codebase
```

- **One fact, one home.** Requirements → `product/`, landscape → `research/`,
  design → `engineering/`. Don't duplicate.
- **Cite or flag.** Research claims carry a source; uncited → labelled an assumption.
- **Contracts are law.** `engineering/interfaces/` is what modules build against.

DISCOVERY (`/solo:discover`) fills `product/` + `research/`; PLAN (`/solo:plan`)
fills `engineering/`. See the project root `CLAUDE.md` for how the pipeline runs.
