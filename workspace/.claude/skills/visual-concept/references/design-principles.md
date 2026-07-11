---
od:
  mode: design-system
  craft.requires:
    - state-coverage
    - anti-ai-slop
    - accessibility-baseline
---

# Design Principles for Visual Concepts

## Core tenets

### 1. Every surface defines all 4 states upfront

```html
<section data-state="populated">
  <div data-state-content="loading">...</div>
  <div data-state-content="empty">...</div>
  <div data-state-content="error">...</div>
  <div data-state-content="populated">...</div>
</section>
```

No screen is ever "done" without its loading, empty, error, and populated
states. This is not optional — it's the contract.

### 2. HTML is a communication artifact, not production code

The template is a shared document for human + AI collaboration:
- **Humans** read the rendered preview to evaluate layout and flow.
- **AI** reads the commented source to understand intent.
- **Comments** explain *why*, not just *what*.

### 3. Self-contained, zero build step

Every concept file runs in any modern browser with zero setup:
- Tailwind via CDN (no npm, no build).
- No React, no framework — pure HTML + CSS + vanilla JS.
- Copy the file anywhere; it just works.

### 4. Printable and markdownable

- `@media print` styles ensure concepts render cleanly on paper/PDF.
- The companion `README.md` captures design decisions in plain markdown
  that can be copied into docs, PRs, or tickets.

### 5. Progressive disclosure

- Start with the populated state (the primary design surface).
- Add empty state (zero-data scenario).
- Add error state (failure scenario).
- Add loading state (transient state).
- Each state is a `<div data-state-content="...">` — easy to add later.

## Anti-patterns ("Never" list)

- **Never** use raw hex colors without a comment explaining the token.
- **Never** leave a placeholder (`[...]`) unfilled before calling a concept
  "complete" — replace every `[Name]`, `[label]`, etc.
- **Never** add framework imports (React, Vue, Svelte) — pure HTML only.
- **Never** ship a concept without at least populated + empty states.
- **Never** use Lorem Ipsum — use realistic copy
  that matches the actual product language.

## Accessibility baseline

- All interactive elements must be keyboard-reachable (`tabindex` if needed).
- Buttons must have visible text labels (not icon-only without `aria-label`).
- Color is never the sole differentiator (add icons or text markers).
- Focus indicators must be visible (Tailwind's `focus:ring` utilities).
- Contrast ratio minimum: 4.5:1 for body text, 3:1 for large text.

## Reference

- **Portal CSS variables**: use project-specific token names such as
  `--color-primary`, `--color-fg-ink`, `--radius-md`, etc. in concepts
  that target the host project.
- **State coverage**: `.claude/skills/visual-concept/references/design-principles.md`
  — detailed guidance on loading/empty/error/populated patterns.
