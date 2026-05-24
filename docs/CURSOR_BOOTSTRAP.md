# Cursor Bootstrap

This template assumes you will use one strong assistant inside Cursor for the full change lifecycle.

## One-Time Setup

1. Open the repo in Cursor.
2. Run:

   ```powershell
   python .\scripts\bootstrap_project.py --workspace . --install-dev
   ```

3. Confirm `.cursor/mcp.json` points at the local Python interpreter and `tools/shared_memory_mcp/serve.py`.
4. Start a fresh Cursor chat in the workspace.
5. In the first message or first tool-use pass, read:
   - `AGENTS.md`
   - `AI_CONTEXT.md`
   - the newest `COLDSTART_HANDOFF_YYYYMMDD.md`
   - `.ai-solo/status.json`
   - `.ai-solo/plan.md`
   - `.ai-solo/current_action.md`

## Daily Use

For each substantial task:

1. refresh the memory files first
2. decide whether OpenSpec is required
3. write the plan artifact before production edits
4. stop and ask the user if a decision-critical ambiguity remains
5. implement the task yourself once the plan is clear
6. record review findings before the fix pass
7. refresh durable memory before closing the loop

## Model Choice

The template does not pre-bind a specific model name.

Use whichever stronger assistant you trust in Cursor. The workflow is role-driven and single-assistant:

- the same assistant plans
- the same assistant implements
- the same assistant reviews
- the same assistant self-fixes

## If MCP Is Unavailable

Cursor can still operate by reading and writing the shared files directly, but it loses structured search and auto-rendered action summaries from the MCP layer.
