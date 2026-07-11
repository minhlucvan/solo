# Concept: [Name]

**Target:** [Screen/Component/Flow]
**Date:** [YYYY-MM-DD]
**Status:** `Draft` → `Review` → `Final`

---

## States covered

| State | Implemented | Preview |
|-------|------------|---------|
| Loading | ☐ | Skeleton/spinner while data fetches |
| Empty | ☐ | Zero-state with CTA |
| Error | ☐ | Error message with retry action |
| Populated | ☐ | Default data-present view |

---

## Design decisions

<!-- Key choices explained for human + AI readers.
     Why this layout? Why these colors? What interactions? -->

### Layout
- **Structure:** [Single column / Sidebar + content / Grid]
- **Breakpoints:** [How it responds at sm/md/lg/xl]
- **Rationale:** [Why this layout was chosen]

### Visual language
<!-- Reference the actual CSS variable names or Tailwind classes used -->
- **Primary color:** `purple-600` (trust, action)
- **Surface:** `white` on `gray-50` (clean, minimal)
- **Typography:** `font-semibold` headings, `text-sm` body

### States & interactions
- **Loading:** Skeleton placeholders matching content dimensions
- **Empty:** Icon + heading + description + CTA button
- **Error:** Red alert box + message + Retry button
- **Hover:** Buttons darken by 100 (`hover:bg-purple-700`)

---

## Review notes

<!-- Human and AI add notes during iteration.
     Each note should include: date, author, what changed, why. -->

### v1 — Initial concept ([YYYY-MM-DD])
- Created the first HTML mockup
- Covers all 4 states with data-state toggles
- [Add more notes as iteration progresses]

---

## Files

| File | Purpose |
|------|---------|
| `template.html` | Interactive HTML mockup with state toggles |
| `README.md` | This file — printable docs, design rationale |
