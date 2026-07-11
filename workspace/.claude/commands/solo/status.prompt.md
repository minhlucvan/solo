---
tags: []
---
# /solo:status — Show aggregate project status

## Instructions

1. Run `solo-status .` to aggregate all module states.
2. Run `solo-state read .solo/state.json` to get parent state.
3. Present a unified dashboard to the user:
   - Current phase
   - Per-module status with change counts
   - Blocked modules (and why)
   - Pending modules
   - Completed modules
   - Overall progress percentage
