# Collaboration Flow — Visual Concept Mode

## The loop: Propose → Review → Revise → Approve

This is "plan mode but in HTML." The agent and human work in a tight
feedback loop to arrive at a shared visual understanding.

```
  HUMAN                    AGENT                    BROWSER
  ─────                    ─────                    ──────
    │                        │                        │
    │  /solo:concept         │                        │
    │──────────────────────▶│                        │
    │                        │  Create .concepts/<n>/  │
    │                        │    ├ template.html     │
    │                        │    └ README.md         │
    │                        │  Start live server     │
    │                        │──────────────────────▶│
    │                        │  Report URL            │  Renders page
    │◀──────────────────────│                        │
    │                        │                        │
    │  "Move button left"    │                        │
    │──────────────────────▶│                        │
    │                        │  Edit template.html    │
    │                        │  Add comment explaining│
    │                        │──────────────────────▶│  Auto-refresh
    │◀──────────────────────│                        │  Shows changes
    │                        │                        │
    │  "Add loading state"   │                        │
    │──────────────────────▶│                        │
    │                        │  Add data-state divs   │
    │                        │──────────────────────▶│  Auto-refresh
    │◀──────────────────────│                        │
    │                        │                        │
    │  "Looks good, approve" │                        │
    │──────────────────────▶│                        │
    │                        │  Concept final → docs  │
```

## When to use

- **Exploring a new UI concept** — before writing any production code.
- **Communicating a design idea** — when words alone aren't enough.
- **Reviewing interaction flow** — to check all states and transitions.
- **Documenting a UI decision** — the HTML + README.md become the artifact.

## Rules for the agent

1. **Always include all placeholders filled** — replace `[Name]`, `[Label]`
   with real content based on context. Never leave brackets unfilled.

2. **Always start with populated state** — build the primary surface first,
   then add empty/error/loading. This gives the human something to react to
   immediately.

3. **Always add comments** — every section should have a `<!-- AI NOTE -->`
   or `<!-- Section description -->` explaining intent. The human reads the
   rendered page; future AI reads the source.

4. **One concept per session** — don't create multiple concept directories
   in one turn unless explicitly asked. Focus on iterating one artifact to
   completion.

5. **After each edit, report what changed** — summarize the edit in
   natural language: "I moved the button to the left and changed the
   primary color from blue to purple per your feedback."

## Rules for the human

1. **View the URL first** — open the live server URL before requesting
   changes. Seeing the rendered output prevents miscommunication.

2. **Be specific** — "move the Save button to the right side, below the
   form" is better than "make it look better."

3. **Use the state toggles** — click Loading/Empty/Error buttons in the
   bottom-right corner to preview all states without asking the agent.

4. **Say "approve" when done** — this signals the concept is final and
   ready to be used as a reference artifact.
