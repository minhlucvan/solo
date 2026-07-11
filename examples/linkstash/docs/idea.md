# Idea: linkstash

A tiny bookmark manager that demonstrates the Solo project layout end to end.

- **core** — an in-memory store: `save`, `search`, `get`, `ping`.
- **api** — a CLI frontend (`linkstash add|find|ping`) that consumes `core::store`.

The two modules are developed in isolation behind the `core::store` interface
contract (`docs/interfaces/core--api.md`) and wired together in `integration/`.

This is a worked example for the [runbook](../../runbook.md).
