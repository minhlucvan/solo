---
tags: []
---
# /solo:archive — Archive a shipped change

Consult these skills before acting:
- .claude/skills/documentation-and-adrs/SKILL.md

## Instructions

Move a completed change out of the active set into the dated archive:

`solo-spec archive "<change>"`

This renames `.solo/spec/changes/<change>/` →
`.solo/spec/changes/archive/YYYY-MM-DD-<change>/`. Verify with
`solo-spec list` that the change is no longer active, then report the archive path.
