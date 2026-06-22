# Codex Bootstrap

This template assumes you will use one Codex strong-model lead for the full change lifecycle.

## One-Time Setup

1. Open the repo in Codex.
2. Run:

   ```powershell
   python .\scripts\bootstrap_project.py --workspace . --install-dev
   ```

3. Confirm `.codex/mcp.json` points at the local Python interpreter and `tools/shared_memory_mcp/serve.py` when you want MCP-backed shared memory.
4. Start a fresh Codex chat in the workspace.
5. In the first message or first tool-use pass, read:
   - `AGENTS.md`
   - `AI_CONTEXT.md`
   - the newest `COLDSTART_HANDOFF_YYYYMMDD.md`
   - `.ai-solo/status.json`
   - `.ai-solo/plan.md`
   - `.ai-solo/current_action.md`

## Daily Use

For each substantial task:

1. hydrate durable memory first
2. decide the risk level: `trivial`, `standard`, or `formal`
3. decide whether OpenSpec is required
4. write the plan artifact before production edits
5. stop and ask the user if a decision-critical ambiguity remains
6. implement the task yourself once the plan is clear
7. record review findings before the fix pass
8. run `python .\scripts\validate_workflow.py --workspace .`
9. refresh durable memory before closing the loop

## Model Choice

The template is Codex-first and does not pre-bind a specific model version.

Use the strongest Codex model you trust for the task. The workflow is role-driven and single-lead:

- the same Codex lead plans
- the same Codex lead implements
- the same Codex lead reviews
- the same Codex lead self-fixes
- the same Codex lead validates and closes out

## If MCP Is Unavailable

Codex can still operate by reading and writing the shared files directly, but it loses structured search, controlled state transitions, and auto-rendered action summaries from the MCP layer.
