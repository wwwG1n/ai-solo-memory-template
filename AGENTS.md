# Workspace Instructions

This project uses `AI_CONTEXT.md` as compact long-lived memory, the newest `COLDSTART_HANDOFF_*.md` as the detailed recovery pack, and `.ai-solo/` as active workflow memory.

## Start Of Session

Before doing substantive work:

1. Read `AI_CONTEXT.md`.
2. Read the newest `COLDSTART_HANDOFF_*.md` if one exists.
3. Read `.ai-solo/status.json`.
4. Read `.ai-solo/plan.md`.
5. Read `.ai-solo/current_action.md`.
6. If present, read `.ai-solo/task_board.md`, `.ai-solo/review_findings.md`, and `.ai-solo/blockers.md`.

## Default Workflow Roles

One lead assistant owns the full change from start to finish.

The same assistant moves through these staged owners:

- `solo_plan`
- `solo_execute`
- `solo_review`
- `solo_fix`

Do not split planning, implementation, review, or fix ownership across multiple assistants unless the human explicitly asks you to.

## Planning Quality Bar

- Planning outputs must be detailed enough that the same assistant could execute the task without inventing missing steps.
- For lightweight changes, planning must be written into `.ai-solo/plan.md`.
- For medium and large changes, planning must be written into OpenSpec proposal/tasks files and summarized in `.ai-solo/plan.md`.
- Every substantial plan should include:
  - the requested outcome and non-goals
  - the files or modules expected to change
  - the exact implementation order
  - the validation and test steps
  - open risks, ambiguities, or required approvals
  - a self-execution blueprint explaining how the assistant will carry out the work itself

## Shared Memory Rules

- Treat `AI_CONTEXT.md` as the compact working journal.
- Treat the newest `COLDSTART_HANDOFF_*.md` as the detailed recovery handoff.
- Treat `.ai-solo/` as the source of truth for the active change.
- Treat `.ai-solo/plan.md` as the required plan artifact for lightweight changes.
- Prefer using the shared-memory MCP server when available.
- If MCP is unavailable, update the files directly and keep them consistent.
- Do not invent task completion, review results, blockers, or test outcomes.
- If `status.json` says `execution_gate` is `plan_then_execute_same_assistant`, the assistant must write the plan artifact before production code edits and may continue implementation only after blockers are resolved.
- If ambiguity affects behavior, API, schema, security intent, evaluation protocol, or other decision-critical scope, stop and ask the user instead of guessing.

## OpenSpec Gate

Use OpenSpec before implementation when any of the following are true:

- The change adds a new feature or capability.
- The change touches API, schema, contract, auth, or security behavior.
- The change spans more than 3 production files.
- The implementation is expected to take more than 45 minutes.

## End Of Each Meaningful Round

Before ending a meaningful round:

1. Refresh `AI_CONTEXT.md`.
2. Refresh the newest `COLDSTART_HANDOFF_*.md` too unless the exchange was truly trivial.
3. Refresh `.ai-solo/status.json`.
4. Refresh `.ai-solo/plan.md` when the plan changed.
5. Update `.ai-solo/current_action.md` if the next action changed.
6. Append a structured event to `.ai-solo/events.jsonl`.

Keep updates concise and operational.
