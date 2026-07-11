---
tags: []
---
# /solo:ship — Version bump, changelog, release

Consult these skills before acting:
- .claude/skills/git-workflow-and-versioning/SKILL.md
- .claude/skills/documentation-and-adrs/SKILL.md

## Instructions

1. Run `solo-state enter .solo/state.json ship`.

2. Determine version bump from user input (`--bump major|minor|patch`). Default: patch.

3. Update `CHANGELOG.md` with changes since last release (read from `.solo/spec/changes/archive/` entries).

4. Update version in `solo.yaml`.

5. Generate `RELEASE_NOTES.md` summarizing changes.

6. Git tag the release (e.g., `v0.2.0`).

7. Present release artifacts to user for final sign-off.

8. On approval, call `solo-state complete .solo/state.json ship --status done`.
