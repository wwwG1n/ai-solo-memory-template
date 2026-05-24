# Workflow

## Default Flow

1. The lead assistant receives the request in Cursor.
2. The assistant reads `AGENTS.md`, `AI_CONTEXT.md`, the newest `COLDSTART_HANDOFF_*.md` when present, `.ai-solo/status.json`, `.ai-solo/plan.md`, and `.ai-solo/current_action.md`.
3. The assistant decides whether the OpenSpec gate is required.
4. The assistant writes `.ai-solo/plan.md` for lightweight changes, or OpenSpec proposal/tasks files plus a summary in `.ai-solo/plan.md` for medium and large changes.
5. If the request is still ambiguous in a decision-critical way, the assistant records the blocker and asks the user instead of guessing.
6. If the request is clear, the assistant moves the workflow to `solo_execute` and implements the plan.
7. After implementation, the assistant moves the workflow to `solo_review` and reviews the diff, tests, regressions, and security posture.
8. If findings exist, the assistant records them, moves to `solo_fix`, fixes only the recorded issues, and then runs another review pass.
9. If review finds design drift, the assistant returns the workflow to `solo_plan` and replans instead of patching blindly.
10. If no open findings remain, the assistant marks the change `done` and refreshes durable memory.

## OpenSpec Gate

OpenSpec is mandatory when any of the following are true:

- new feature or new capability
- API, schema, contract, auth, or security change
- more than 3 production files touched
- estimated implementation time exceeds 45 minutes

Required skills in this phase:

- `openspec-context-loading`
- `openspec-proposal-creation`

## Planning Phase

Lead assistant responsibilities:

- explicit startup skill routing via `using-superpowers`
- architecture and strategy review using `best-minds` when tradeoffs are non-obvious
- write a detailed plan that is executable without hidden assumptions
- update `.ai-solo/status.json`
- write `.ai-solo/plan.md` for lightweight changes
- update `.ai-solo/task_board.md`
- update `.ai-solo/current_action.md`
- refresh durable memory when the round materially changes project understanding

Every substantial plan must include:

- intended outcome and non-goals
- files or modules expected to change
- concrete implementation order
- validation and test steps
- risks, ambiguities, and approvals needed
- a self-execution blueprint

The assistant must not jump into production code before the plan artifact exists.

## Execution Phase

Lead assistant responsibilities:

- read shared memory before starting
- follow `.ai-solo/task_board.md` or OpenSpec `tasks.md`
- append events and blockers
- refresh durable memory if execution materially changes project understanding
- stop and ask if an unplanned ambiguity would change behavior or evaluation protocol

## Review Phase

Lead assistant responsibilities:

- read diff, test output, and shared memory
- apply `pr-reviewer`
- apply `review-plan-implementation` when there is a plan or OpenSpec task list
- apply a `best-minds` security pass on security-sensitive changes
- record findings in `.ai-solo/review_findings.md`
- refresh durable memory when review changes the next safe recovery step

## Self-Fix Loop

The shared-memory sidecar decides the next phase from review findings:

- any `design_drift` finding returns to `planning`
- any other open finding returns to `fix_pending`
- no open findings allows `done`

`high` and `critical` findings always block completion.
