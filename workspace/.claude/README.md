# .claude/ — Solo tooling (workspace-owned)

This directory carries the **full Solo tooling** for building products — the
`/solo:*` commands, engineering skills, subagents, workflows, and hooks. It is
part of the **workspace surface** and is the **home** of this tooling (the Solo
framework repo keeps no `.claude/` of its own). Because it ships inside the
`workspace/` template, a scaffolded project runs the whole pipeline with no
external install step.

```
.claude/
├── commands/solo/   # /solo:* slash commands — the pipeline phases
│                    #   init · discover · brainstorm · research · prd · plan
│                    #   develop · integrate · review · ship · status · resume
│                    #   propose · spec · spec-pr · plan-change · implement
│                    #   address-review · merge-pr · archive · template
├── agents/          # subagents: product-owner · researcher · architect · developer
├── skills/          # engineering + solo skills, loaded per phase, e.g.
│                    #   test-driven-development · code-review-and-quality
│                    #   security-and-hardening · incremental-implementation
│                    #   project-discovery · spec-review-and-quality
│                    #   documentation-and-adrs · git-workflow-and-versioning · …
├── workflows/       # .js orchestration used by the commands, e.g.
│                    #   pipeline-driver · ship-code · ship-plan · spec-change
│                    #   spec-pr · merge-pr · address-review · author-review · …
├── hooks/           # lifecycle hooks: on-implement · on-review · on-verify · on-archive
├── .solo-version    # tooling version this workspace was installed with
└── README.md        # this file
```

## Updating

This tooling is a **pinned copy**. To upgrade the workspace to a newer Solo,
re-run `/solo:init` in the project — the installer refreshes `.claude/` from the
current framework and touches nothing else (product code and docs are untouched).

> Don't hand-edit these files here — this is a mirror. Improve the tooling in the
> **Solo framework repo** (the other development angle), run
> `scripts/sync-workspace-tooling.sh`, and re-install. See the framework repo's
> `docs/development-angles.md`.
