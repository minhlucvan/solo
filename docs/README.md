# docs/ — Standard Structure

Every Solo project uses the same documentation layout so agents and humans always
know where a fact lives. Each top-level folder maps to a role on the team.

```
docs/
├── idea.md                     # the seed idea (one paragraph) — the starting point
│
├── product/                    # Product Owner — the WHAT & WHY
│   ├── brief.md                # vision, problem, target users, value proposition
│   ├── prd.md                  # product requirements document
│   ├── personas.md             # who we're building for
│   └── user-stories.md         # stories + Given/When/Then acceptance criteria
│
├── research/                   # Researcher — the LANDSCAPE
│   ├── market-landscape.md     # domain, demand, positioning
│   ├── competitor-analysis.md  # who else, how, gaps
│   ├── technical-approach.md   # viable approaches + trade-offs
│   └── references.md           # cited sources
│
├── engineering/                # Architect — the HOW (system level)
│   ├── architecture.md         # C4 / data flow / runtime paths
│   ├── tech-stack.md           # chosen stack, each with a reason
│   ├── interfaces/             # interface contracts (source of truth; solo-stub/audit)
│   │   └── <provider>--<consumer>.md
│   └── decisions/              # ADRs — one file per significant decision
│       └── NNNN-title.md
│
└── audit/                      # Brownfield only — current-state of an existing codebase
    ├── codebase-map.md         # what exists, where
    ├── architecture-current.md # how it works today
    └── constraints.md          # what must not break; migration limits
```

## Who writes what

| Folder | Owner (subagent) | Produced by |
|---|---|---|
| `idea.md` | you / Product Owner | `/solo:init`, `/solo:brainstorm` |
| `product/` | `product-owner` | `/solo:brainstorm`, `/solo:prd` |
| `research/` | `researcher` | `/solo:research` |
| `engineering/` | `architect` | `/solo:plan` |
| `audit/` | `architect` + `researcher` | `/solo:discover` (brownfield) |

## Conventions

- **One fact, one home.** A market claim lives in `research/`, a requirement in
  `product/`, a design decision in `engineering/`. Don't duplicate across folders.
- **Cite or flag.** Research claims carry a source; anything uncited is labelled
  an assumption.
- **Contracts are law.** `engineering/interfaces/` is the source of truth modules
  build against — after `/solo:plan` they sync into `.solo/spec/specs/`.
- **Keep it short.** Decision-dense over exhaustive. A doc nobody reads is waste.

See [`runbook.md`](runbook.md) for how these are produced across the greenfield
and brownfield flows.
