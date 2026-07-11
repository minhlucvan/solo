# .claude/ — Solo tooling (installed)

This directory holds the **Solo tooling** for building this product: the
`/solo:*` slash commands, the engineering skills, and the specialist subagents
(`product-owner`, `researcher`, `architect`, `developer`).

It is **installed** — the Solo installer (`/solo:init`, backed by the
`workspace-install` skill) copies these assets from the Solo framework at init
time:

```
.claude/
├── commands/solo/   # /solo:init, discover, plan, develop, implement, ...
├── skills/          # test-driven-development, code-review-and-quality, ...
├── agents/          # product-owner, researcher, architect, developer
└── settings.json    # project settings (optional)
```

To **update** the tooling to a newer Solo version, re-run the installer — it
re-copies the current assets without touching your product code or docs.

> You normally don't edit these files here. Improve the tooling in the **Solo
> framework repo** (the other development angle), then re-install. See the Solo
> repo's `docs/development-angles.md`.
