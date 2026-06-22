# ai-solo-memory-template

Public template for a Codex strong-model coding workflow:

`Codex lead -> explicit plan artifact -> OpenSpec gate when needed -> implementation -> review -> self-fix -> workflow validation -> final closeout`

This template does not try to synchronize private chat history. Instead, it gives Codex a durable workflow memory layer that survives new chats, restarts, and review loops:

- `AI_CONTEXT.md` for compact long-lived memory
- the newest `COLDSTART_HANDOFF_YYYYMMDD.md` for detailed cold-start recovery
- `.ai-solo/` for active task state, blockers, review results, and the working plan
- a local Python MCP server for structured reads, writes, search, and state transitions
- a workflow validator that catches stale memory, unfinished plans, missing review, and incomplete OpenSpec gates

## What You Get

- A shared workflow directory at `.ai-solo/`
- A required `.ai-solo/plan.md` planning artifact with frontmatter for `change_id`, `risk_level`, and `openspec_required`
- A `COLDSTART_HANDOFF_YYYYMMDD.md` file created during bootstrap
- Codex workspace instructions in `AGENTS.md`
- Codex MCP config example in `.codex/mcp.json`
- A Python shared-memory MCP server in `tools/shared_memory_mcp/`
- A workflow validator in `scripts/validate_workflow.py`
- OpenSpec starter structure in `spec/`
- Solo workflow docs in `docs/`

## Quick Start

1. Create a fresh repo from this template or clone it.
2. Run:

   ```powershell
   python .\scripts\bootstrap_project.py --workspace . --install-dev
   ```

   Bootstrap is non-destructive by default. It fills missing or placeholder files, preserves real task state, and writes `.bak` files only when `--force` is used.

3. Open the project root in Codex. Codex should use:
   - `AGENTS.md`
   - `AI_CONTEXT.md`
   - the newest `COLDSTART_HANDOFF_YYYYMMDD.md`
   - `.ai-solo/status.json`
   - `.ai-solo/plan.md`
   - `.ai-solo/current_action.md`
   - `.codex/mcp.json` as the local MCP example
4. Start the task with Codex. The same Codex lead should first read:
   - `AGENTS.md`
   - `AI_CONTEXT.md`
   - the newest `COLDSTART_HANDOFF_YYYYMMDD.md`
   - `.ai-solo/status.json`
   - `.ai-solo/plan.md`
   - `.ai-solo/current_action.md`
5. Codex must write the plan artifact before production code edits. If the request is clear, it then continues implementation itself.
6. Before closeout, run:

   ```powershell
   python .\scripts\validate_workflow.py --workspace .
   ```

## Workflow Contract

- One Codex lead owns planning, implementation, review, fix passes, validation, and closure.
- The workflow is role-staged, not multi-assistant. The same Codex lead moves through `solo_plan`, `solo_execute`, `solo_review`, and `solo_fix`.
- Before editing production code, Codex must write `.ai-solo/plan.md`, or OpenSpec proposal/tasks files plus a summary in `.ai-solo/plan.md`.
- If behavior, API, schema, security intent, evaluation protocol, or other decision-critical requirements are ambiguous, Codex must stop, record the blocker, and ask the user instead of guessing.
- Medium and large changes must go through the OpenSpec gate before implementation.
- Review findings must be written down before the self-fix pass starts.
- `high` and `critical` review findings always block `done`.
- `scripts/validate_workflow.py` is the machine-checkable closeout gate.

## Risk Levels

Use `.ai-solo/plan.md` frontmatter to choose the workflow weight:

- `trivial`: docs, comments, typos, and single-file low-risk fixes. Use a compact plan and validation note.
- `standard`: normal bug fixes and contained features. Use the full plan artifact and review loop.
- `formal`: new capabilities, API/schema/contract/auth/security changes, more than 3 production files, or work expected to exceed 45 minutes. Set `openspec_required: true`.

## Explicit Skills And Sub-Workflows

The template explicitly routes these skills when they are available:

- `using-superpowers`
- `best-minds`
- `openspec-context-loading`
- `openspec-proposal-creation`
- `pr-reviewer`
- `review-plan-implementation`
- `context-coldstart-pack` as the durable memory convention this template builds on

The main sub-workflows are:

- session bootstrap and memory hydrate
- planning and ambiguity gate
- OpenSpec gate for medium and large changes
- implementation
- review
- self-fix and re-review
- workflow validation
- closure and durable-memory refresh

See [docs/SKILLS_AND_SUBWORKFLOWS.md](docs/SKILLS_AND_SUBWORKFLOWS.md) for the concrete mapping.

## Repository Layout

```text
.ai-solo/                  Active workflow memory
.ai-solo/plan.md           Required plan artifact
.codex/mcp.json            Codex MCP config example for the shared-memory server
AGENTS.md                  Codex workspace instructions
docs/                      Workflow, bootstrap, rules, architecture, and skills docs
scripts/bootstrap_project.py
scripts/validate_workflow.py
spec/                      OpenSpec starter structure
tools/shared_memory_mcp/   Python MCP server
tests/                     Unit and integration-oriented tests
AI_CONTEXT.md              Compact long-lived project memory
COLDSTART_HANDOFF_*.md     Detailed cold-start recovery pack
```

## Key Design Choices

- Shared state lives in files first, not hidden chat state.
- Durable memory follows the local `context-coldstart-pack` dual-file pattern.
- MCP adds structured access and search, but files remain the truth source.
- Status changes are constrained by a workflow state machine.
- Plans include risk-level frontmatter so small tasks can stay lightweight.
- Bootstrap is non-destructive by default.
- The default execution gate is `plan_then_execute_same_assistant`.
- OpenSpec is mandatory for formal changes.
- Review findings control whether Codex replans, fixes locally, or closes the loop.
- Validator checks catch stale memory and unsafe closeout states before final handoff.

## Verification

After bootstrap with `--install-dev`, run:

```powershell
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe .\scripts\validate_workflow.py --workspace .
```

## License

MIT
