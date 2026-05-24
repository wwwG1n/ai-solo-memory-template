# ai-solo-memory-template

Public template for a single strong-model coding workflow in Cursor:

`lead assistant -> explicit plan artifact -> OpenSpec gate when needed -> implementation -> review -> self-fix -> final closeout`

This template does not try to synchronize private chat history. Instead, it gives one strong assistant a durable workflow memory layer that survives new Cursor chats, restarts, and review loops:

- `AI_CONTEXT.md` for compact long-lived memory
- the newest `COLDSTART_HANDOFF_YYYYMMDD.md` for detailed cold-start recovery
- `.ai-solo/` for active task state, blockers, review results, and the working plan
- a local Python MCP server for structured reads, writes, and search

## What You Get

- A shared workflow directory at `.ai-solo/`
- A required `.ai-solo/plan.md` planning artifact
- A `COLDSTART_HANDOFF_YYYYMMDD.md` file created during bootstrap
- Cursor project rules in `.cursor/rules/`
- Cursor MCP config in `.cursor/mcp.json`
- A Python shared-memory MCP server in `tools/shared_memory_mcp/`
- OpenSpec starter structure in `spec/`
- Solo workflow docs in `docs/`

## Quick Start

1. Create a fresh repo from this template or clone it.
2. Run:

   ```powershell
   python .\scripts\bootstrap_project.py --workspace . --install-dev
   ```

3. Open the project root in Cursor. Cursor should detect:
   - `AGENTS.md`
   - `AI_CONTEXT.md`
   - the newest `COLDSTART_HANDOFF_YYYYMMDD.md`
   - `.cursor/rules/`
   - `.cursor/mcp.json` rewritten to the local `.venv` interpreter when available
4. Start the task in whichever strong assistant you want to use in Cursor. That same assistant should first read:
   - `@AGENTS.md`
   - `@AI_CONTEXT.md`
   - the newest `@COLDSTART_HANDOFF_YYYYMMDD.md`
   - `@.ai-solo/status.json`
   - `@.ai-solo/plan.md`
   - `@.ai-solo/current_action.md`
5. The assistant must write the plan artifact before production code edits. If the request is clear, it then continues implementation itself.

## Workflow Contract

- One lead assistant owns planning, implementation, review, fix passes, and closure.
- The workflow is role-staged, not multi-assistant. The same assistant moves through `solo_plan`, `solo_execute`, `solo_review`, and `solo_fix`.
- Before editing production code, the assistant must write `.ai-solo/plan.md`, or OpenSpec proposal/tasks files plus a summary in `.ai-solo/plan.md`.
- If behavior, API, schema, security intent, evaluation protocol, or other decision-critical requirements are ambiguous, the assistant must stop, record the blocker, and ask the user instead of guessing.
- Medium and large changes must go through the OpenSpec gate before implementation.
- Review findings must be written down before the self-fix pass starts.
- `high` and `critical` review findings always block `done`.

## Explicit Skills And Sub-Workflows

The template explicitly routes these skills:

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
- closure and durable-memory refresh

See [docs/SKILLS_AND_SUBWORKFLOWS.md](docs/SKILLS_AND_SUBWORKFLOWS.md) for the concrete mapping.

## Repository Layout

```text
.ai-solo/                  Active workflow memory
.ai-solo/plan.md           Required plan artifact
.cursor/rules/             Cursor rules for planning, OpenSpec gating, and review
.cursor/mcp.json           Cursor MCP config for the shared-memory server
docs/                      Workflow, bootstrap, rules, architecture, and skills docs
scripts/bootstrap_project.py
spec/                      OpenSpec starter structure
tools/shared_memory_mcp/   Python MCP server
tests/                     Unit and integration-oriented tests
AI_CONTEXT.md              Compact long-lived project memory
COLDSTART_HANDOFF_*.md     Detailed cold-start recovery pack
AGENTS.md                  Cross-session project instructions
```

## Key Design Choices

- Shared state lives in files first, not hidden chat state.
- Durable memory follows the local `context-coldstart-pack` dual-file pattern.
- MCP adds structured access and search, but files remain the truth source.
- Plans are intentionally detailed and include a self-execution blueprint.
- The default execution gate is `plan_then_execute_same_assistant`.
- OpenSpec is mandatory for medium and large changes.
- Review findings control whether the assistant replans, fixes locally, or closes the loop.

## Verification

After bootstrap with `--install-dev`, run:

```powershell
.\.venv\Scripts\python.exe -m pytest
```

## License

MIT
