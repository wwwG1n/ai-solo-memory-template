# Implementation Tasks

1. [x] Define structured review-cycle and review-state data, state revision, and legal finding statuses.
2. [x] Add a cross-process mutation lock and atomic append/read support in the file store.
3. [x] Enforce valid plans/OpenSpec and owner-phase mapping before `executing`; enforce expected revisions on mutations.
4. [x] Preserve unresolved findings across review cycles and require completion evidence.
5. [x] Update MCP tool signatures and the validator to consume structured state.
6. [x] Refresh bootstrap behavior, dependency pinning, and trust-boundary documentation.
7. [x] Add bypass, overwrite, evidence, and revision-conflict regression tests.
8. [x] Run full tests and validator; inspect the final diff and push the commit.
