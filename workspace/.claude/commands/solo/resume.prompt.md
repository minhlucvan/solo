---
tags: []
---
# /solo:resume — Resume from last checkpoint

## Instructions

1. Read `.solo/state.json` to find the current phase.
2. Check each module's `.solo/state.json` for their current status.
3. Present a summary of where things left off.
4. Dispatch to the appropriate phase workflow to continue:
   - If research was in progress → run `/solo:research`
   - If plan was in progress → run `/solo:plan`
   - If develop was in progress → run `/solo:develop`
   - etc.
