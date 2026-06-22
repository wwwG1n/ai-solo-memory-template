# Codex Rules

## Rule Set

### Bootstrap

Always applies.

Purpose:

- load `AGENTS.md`
- load `AI_CONTEXT.md`
- load the newest `COLDSTART_HANDOFF_*.md` when present
- load `.ai-solo/plan.md`
- load active workflow-memory files
- enforce explicit workflow awareness

### Planning

Planning-only rule.

Purpose:

- keep Codex focused on planning before production edits
- call `best-minds` for non-obvious architecture and safety tradeoffs when available
- choose the correct risk level: `trivial`, `standard`, or `formal`
- update action and task state
- force detailed planning with a self-execution blueprint for non-trivial work
- force a human clarification stop when decision-critical ambiguity remains

### OpenSpec Gate

Formal change gate.

Purpose:

- force explicit OpenSpec usage
- call `openspec-context-loading`
- call `openspec-proposal-creation`
- require `openspec_required: true` in `.ai-solo/plan.md`

### Review Loop

Review-only rule.

Purpose:

- call `pr-reviewer`
- call `review-plan-implementation`
- call `best-minds` on security-sensitive diffs
- block `done` on open findings
- force explicit recording of findings before self-fix

### Validation

Closeout-only rule.

Purpose:

- run `scripts/validate_workflow.py`
- catch stale durable memory
- catch unfinished plan placeholders
- catch missing review records
- catch incomplete OpenSpec gates
- keep `done` from becoming a purely textual claim

## Editing Guidance

- Keep bootstrap rules small and stable.
- Put project-specific logic in nested docs or `AGENTS.md` sections if the repo later grows multiple subsystems.
- Do not add rules that let Codex skip the plan artifact for non-trivial changes.
