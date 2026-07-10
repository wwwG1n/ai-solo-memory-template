# Proposal: Fix Workflow Integrity Gates

## Why

The current workflow documents plan-first execution, OpenSpec gating, review closure, durable memory, and controlled state transitions, but several of these guarantees are only Markdown conventions. A caller can enter execution without a valid plan, overwrite prior review findings, or close with textual evidence that is not structurally validated. Concurrent sessions can also lose updates.

## What Changes

- Enforce plan/OpenSpec validity and owner-phase assignments before the service enters execution.
- Add state revisions and a cross-process workspace mutation lock.
- Replace review-file overwrite semantics with append-only structured review cycles and a derived review state.
- Require structured review evidence and a reviewed revision before completion.
- Make the command-line validator consume the structured review state.
- Mark durable memory as untrusted data rather than executable instruction, refresh existing handoffs, and pin direct Python dependencies.

## Impact

- Affected capability: `shared-memory-workflow`.
- Affected callers: MCP clients must supply `expected_revision` on status mutations and review calls; review calls that close a workflow must include evidence and a reviewed revision.
- Affected files: shared-memory MCP service/store/models/server, validator, bootstrap, template instructions, tests, and package metadata.
