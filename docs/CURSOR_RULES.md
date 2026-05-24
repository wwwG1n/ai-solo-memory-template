# Cursor Rules

## Rule Set

### `00-bootstrap.mdc`

Always applies.

Purpose:

- load `AGENTS.md`
- load `AI_CONTEXT.md`
- load the newest `COLDSTART_HANDOFF_*.md` when present
- load `.ai-solo/plan.md`
- load active workflow-memory files
- enforce `using-superpowers` startup discipline

### `10-planning.mdc`

Planning-only rule.

Purpose:

- keep Cursor focused on planning before production edits
- call `best-minds` for non-obvious architecture and safety tradeoffs
- update action and task state
- force detailed planning with a self-execution blueprint
- force a human clarification stop when decision-critical ambiguity remains

### `20-openspec-gate.mdc`

Medium and large change gate.

Purpose:

- force explicit OpenSpec usage
- call `openspec-context-loading`
- call `openspec-proposal-creation`

### `30-review-loop.mdc`

Review-only rule.

Purpose:

- call `pr-reviewer`
- call `review-plan-implementation`
- call `best-minds` on security-sensitive diffs
- block `done` on severe findings
- force explicit recording of findings before self-fix

## Editing Guidance

- Keep bootstrap rules small and stable.
- Put project-specific logic in nested `.cursor/rules/` directories if the repo later grows multiple subsystems.
- Do not add rules that let Cursor skip the plan artifact for non-trivial changes.
