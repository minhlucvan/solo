# {{PROJECT_NAME}}

{{PROJECT_GOAL}}

Built with [Solo](https://github.com/minhlucvan/solo) — an autonomous, goal-driven
SDLC framework. This is a **workspace project**: the product. The Solo tooling
that builds it lives in `.claude/` (installed by `/solo:init`).

## Getting started

```bash
# 1. Discovery — idea → research → PRD → docs
/solo:discover

# 2. Plan — brief, architecture, module decomposition
/solo:plan

# 3. Build — autonomous, test-first, module by module
/solo:develop --all

# 4. Integrate → review → ship
/solo:integrate
/solo:review
/solo:ship --bump minor
```

Check progress any time with `/solo:status`; resume with `/solo:resume`.

## Layout

```
.
├── CLAUDE.md          # operating manual for building THIS product
├── solo.yaml          # project + module + milestone config
├── .solo/             # pipeline state (checkpoint/resume)
├── docs/              # product / research / engineering / audit  (see docs/README.md)
├── modules/           # isolated modules, developed behind interface contracts
├── integration/       # cross-module wiring + e2e tests
└── .claude/           # Solo tooling: /solo:* commands, skills, subagents
```

See `docs/README.md` for the documentation structure and the root `CLAUDE.md`
for how the autonomous pipeline operates.
