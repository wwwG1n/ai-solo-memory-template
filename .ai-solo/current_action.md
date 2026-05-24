# Current Action

## Owner

- Current owner: `solo_plan`
- Owner meaning: The same lead assistant is currently in the planning stage.
- Current phase: `planning`

## Required Action

Read the request, decide whether the OpenSpec gate applies, and write a detailed plan before editing production code.

Every substantial plan should include the concrete implementation order, validation steps, risks, and a self-execution blueprint.

If behavior, API, schema, security intent, or evaluation protocol is unclear, record the blocker and ask the user instead of guessing.

Under the default `plan_then_execute_same_assistant` gate, the assistant may continue implementation only after the plan artifact exists and blockers are resolved.
