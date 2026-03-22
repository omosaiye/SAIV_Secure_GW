# Swarm Rules

## Working model
- One agent = one branch = one worktree = one scoped task
- GPT-5.4 is the lead planner/reviewer
- GPT-5.4-mini agents handle scoped implementation tasks

## Merge rules
- Contracts changes require explicit review
- Platform changes require explicit review
- No direct merges to main without passing smoke checks

## Required task output
- changed files
- commands run
- validation results
- known risks
- handoff notes