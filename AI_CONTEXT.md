# AI Context Journal

## Context Metadata

- Context created: 2026-05-17 00:00:00 +00:00
- Last updated: 2026-05-17 00:00:00 +00:00
- Timezone: UTC
- Workspace root: `REPLACE_WITH_PROJECT_ROOT`

## Project Background

- Name: `ai-solo-memory-template`
- Domain: Codex strong-model workflow memory for coding
- Primary goal: help one Codex lead plan, implement, review, self-fix, validate, and recover across new chats without depending on hidden transcript state

## Persistent Context

### Key Paths

- Active workflow memory: `.ai-solo/`
- Detailed recovery handoff: newest `COLDSTART_HANDOFF_*.md`
- Codex workspace instructions: `AGENTS.md`
- Codex MCP config example: `.codex/mcp.json`
- Shared memory MCP server: `tools/shared_memory_mcp/`
- Bootstrap script: `scripts/bootstrap_project.py`
- OpenSpec root: `spec/`

### Locked Decisions

- File-backed memory is the truth source.
- Durable memory follows the local `context-coldstart-pack` dual-file pattern.
- MCP is an access layer, not the only storage layer.
- The workflow is single-assistant and stage-driven, not planner/executor split.
- The plan artifact is mandatory before production code edits.
- Medium and large changes must go through the OpenSpec gate.
- Review findings must be recorded before the self-fix pass begins.
- `scripts/validate_workflow.py` must pass before non-trivial closeout.

### Terminology, Rules, And Formulas

- `AI_CONTEXT.md`: compact long-lived project memory
- `.ai-solo/status.json`: active phase and staged owner
- `.ai-solo/events.jsonl`: append-only shared event stream
- `.ai-solo/current_action.md`: next action instructions for the lead assistant
- `plan_then_execute_same_assistant`: write the plan first, then continue implementation yourself if blockers are resolved
- `high` / `critical` finding: blocks `done`
- `design_drift`: sends the flow back to `planning`

## Current State

- Current objective: initialize the template for a real project
- Current status: Bootstrap only
- Latest blockers: None recorded
- Next recommended step: run the bootstrap script, open the project in Codex, let the Codex lead read the durable-memory files plus `.ai-solo/`, and start the first request

## Experiments Snapshot

- Current or latest experiment: Not run in this session
- Configs: None
- Commands: None
- Hyperparameters: None
- Checkpoints or outputs: None
- Results: None
- Interpretation: This template is for workflow state, not model benchmarking

## Round Log

### 2026-05-24 12:30:00 +08:00

- User request: Prepare a copied workflow template that removes the weak-model lane and lets one strong assistant handle the full coding loop
- New decisions or changes: Switched the template from pair workflow semantics to a solo staged workflow, renamed the active memory layer to `.ai-solo/`, kept the OpenSpec gate and explicit review loop, and preserved the local `context-coldstart-pack` dual-memory convention
- Files touched: `README.md`, `AGENTS.md`, `AI_CONTEXT.md`, `.ai-solo/`, `.codex/mcp.json`, `docs/`, `scripts/bootstrap_project.py`, `tools/shared_memory_mcp/`, `spec/`, and `tests/`
- Experiment or result updates: Local validation should be done with `python -m pytest` after bootstrap
- New blockers or open questions: None recorded
