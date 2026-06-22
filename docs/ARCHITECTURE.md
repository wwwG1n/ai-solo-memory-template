# Architecture

## Goal

Keep one Codex strong-model lead aligned with the project state across planning, implementation, review, self-fix, validation, and future sessions.

## Core Principle

The system does not rely on hidden conversation state. It synchronizes **durable workflow state** instead.

That state is split into three layers:

- `AI_CONTEXT.md`: compact long-lived project memory
- the newest `COLDSTART_HANDOFF_*.md`: detailed cold-start recovery memory
- `.ai-solo/`: active execution and review memory

## Components

### 1. File Truth Layer

The following files are the canonical state:

- `COLDSTART_HANDOFF_*.md`
- `.ai-solo/plan.md`
- `.ai-solo/status.json`
- `.ai-solo/events.jsonl`
- `.ai-solo/task_board.md`
- `.ai-solo/current_action.md`
- `.ai-solo/review_findings.md`
- `.ai-solo/blockers.md`
- `AI_CONTEXT.md`

The lead assistant must treat these files as authoritative, with `AI_CONTEXT.md` and the newest handoff carrying durable project memory and `.ai-solo/` carrying active change state.
The plan file plus `status.json.execution_gate` define when execution can begin.

### 2. MCP Access Layer

The Python server in `tools/shared_memory_mcp/` exposes:

- Resources:
  - `context://current`
  - `tasks://open`
  - `action://current`
  - `review://open-findings`
- Tools:
  - `append_event`
  - `update_status`
  - `render_action`
  - `record_review`
  - `search_events`

The MCP server improves structure and retrieval, but does not replace the files.

### 3. Codex Control Layer

Codex workspace instructions live in `AGENTS.md`, supported by docs in `docs/`, and enforce:

- startup memory loading
- skill routing
- OpenSpec gating
- review loop discipline
- ambiguity-stop behavior before unsafe guessing
- workflow validation before closeout

## Ownership Model

- `solo_plan`: planning and replanning
- `solo_execute`: implementation
- `solo_review`: review and completion decision
- `solo_fix`: local fix pass before re-review

The same assistant owns every stage. The owner field exists to make the current stage explicit in shared memory and recoverable across sessions.

## Phase Model

Valid phases:

- `planning`
- `approved`
- `executing`
- `review_pending`
- `fix_pending`
- `done`

Allowed transitions are enforced by the shared-memory MCP service:

- `planning -> approved|executing`
- `approved -> executing|planning`
- `executing -> review_pending|planning`
- `review_pending -> fix_pending|planning|done`
- `fix_pending -> review_pending|planning`
- `done -> planning`

## Why File-Backed Memory Wins

- It survives new tabs and new sessions.
- It is visible and auditable.
- It degrades gracefully if MCP is temporarily unavailable.
- It preserves a high-signal execution trail without copying raw chat transcripts.
- It can be validated by `scripts/validate_workflow.py` before final handoff.
