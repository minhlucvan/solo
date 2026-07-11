# Solo — Autonomous Software Company in a Claude

A framework of Claude Code workflows + Python tooling that transforms a product idea into production-ready software through fully autonomous, goal-driven SDLC.

## Overview

Solo takes a product goal and autonomously drives it through the entire software lifecycle:

```
IDEA → RESEARCH → ARCHITECT → DECOMPOSE → DEVELOP → INTEGRATE → REVIEW → SHIP
```

**Each module is an isolated project** — modules live under `modules/<name>/` with their own `.solo/` state, their own `openspec/` specs, and their own pipeline. Modules never share code during development — they share only **interface contracts**.

## Architecture

Solo has two layers:

### Python Tools (`uv run solo-*`)

Deterministic CLI tools called by Claude agents during workflows:

| Tool | Purpose |
|---|---|
| `solo-state` | Read/write/validate `.solo/state.json` (checkpoint/resume) |
| `solo-scout` | Discover `modules/*/solo.yaml`, return dependency-ordered list |
| `solo-deps` | Topological sort of modules |
| `solo-status` | Aggregate all module states into unified dashboard |
| `solo-stub` | Generate Python stubs from interface specs |
| `solo-audit` | Validate module exports match interface contract |
| `solo-count` | Count shipped vs pending changes |

### Claude Code Workflows (`.claude/workflows/solo-*.js`)

Workflow scripts that orchestrate the lifecycle using `agent()`, `parallel()`, `pipeline()`:

| Workflow | Purpose |
|---|---|
| `solo-init` | Scaffold project structure |
| `solo-research` | Deep-research domain |
| `solo-plan` | Synthesize brief, architecture, decompose into modules |
| `solo-develop` | Dispatch per-module development pipelines |
| `solo-integrate` | Wire modules together, run cross-module tests |
| `solo-review` | Full system audit |
| `solo-ship` | Release |

## Quick Start

```bash
# Install
pip install solo-sdlc  # or: uv add solo-sdlc

# Verify tools
solo-state --help
solo-scout --help
```

## Project Structure

```
my-project/
├── solo.yaml              # Parent orchestrator config
├── .solo/state.json       # Parent state (decompose, integrate, review, ship)
├── docs/
│   ├── idea.md
│   ├── research.md
│   ├── architecture.md
│   └── interfaces/        # Canonical interface specs
├── modules/
│   ├── core/              # Module — isolated Solo project
│   │   ├── solo.yaml
│   │   ├── .solo/state.json
│   │   ├── openspec/
│   │   ├── src/
│   │   └── tests/
│   └── api/
│       ├── solo.yaml
│       ├── .solo/state.json
│       ├── openspec/
│       ├── src/
│       └── tests/
├── integration/
│   ├── solo.yaml
│   ├── .solo/state.json
│   └── tests/
└── CHANGELOG.md
```

## License

MIT
