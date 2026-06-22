# Skills And Sub-Workflows

## Explicitly Routed Skills

- `using-superpowers`
  - Used at session start to enforce disciplined startup behavior and explicit workflow awareness.
- `best-minds`
  - Used during planning when architecture or strategy tradeoffs are non-obvious.
  - Used again during review for security-sensitive changes.
- `openspec-context-loading`
  - Used before medium and large changes to load the existing spec state.
- `openspec-proposal-creation`
  - Used to create or update `spec/changes/<change-id>/proposal.md`, `tasks.md`, and spec deltas.
- `pr-reviewer`
  - Used during review for correctness, regressions, and missing tests.
- `review-plan-implementation`
  - Used during review to compare the actual implementation against the plan or OpenSpec tasks.
- `context-coldstart-pack`
  - Not invoked as a runtime execution skill here, but this template deliberately follows its durable-memory pattern: `AI_CONTEXT.md` plus `COLDSTART_HANDOFF_*.md`.

## Sub-Workflows

- `Bootstrap And Memory Hydrate`
  - Read `AGENTS.md`, `AI_CONTEXT.md`, the newest `COLDSTART_HANDOFF_*.md`, and `.ai-solo/` before substantive work.
- `Planning And Ambiguity Gate`
  - Write the plan artifact first.
  - Choose `trivial`, `standard`, or `formal` risk level.
  - If a decision-critical ambiguity remains, record it and ask the user instead of guessing.
- `OpenSpec Gate`
  - Mandatory for medium and large changes.
  - Produces proposal, tasks, and spec deltas before execution.
- `Implementation`
  - Execute only after the plan artifact exists and blockers are resolved.
- `Review`
  - Review the diff, tests, regressions, security posture, and plan alignment.
- `Self-Fix And Re-Review`
  - Fix only recorded findings, then review again.
- `Closure And Memory Refresh`
  - Mark the workflow done only after open findings are closed and durable memory is refreshed.
- `Workflow Validation`
  - Run `scripts/validate_workflow.py` before non-trivial closeout.
