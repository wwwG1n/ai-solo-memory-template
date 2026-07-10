## MODIFIED Requirements

### Requirement: Plan Artifact Exists Before Execution

WHEN the workflow enters `executing`,
the shared-memory service SHALL validate a saved plan artifact before changing the status.

#### Scenario: Incomplete plan blocks execution

GIVEN the workflow is in `planning` or `approved`
AND the plan contains a placeholder or lacks required formal OpenSpec artifacts
WHEN a caller requests `executing`
THEN the service rejects the status change
AND leaves the workflow status unchanged.

### Requirement: Workflow Phase Transitions Are Controlled

WHEN the shared-memory service updates workflow status,
the service SHALL require the current state revision and a phase-appropriate owner.

#### Scenario: Stale writer is rejected

GIVEN a caller read revision `4`
AND another caller has committed revision `5`
WHEN the first caller attempts a status update with expected revision `4`
THEN the service rejects the update
AND does not overwrite revision `5`.

### Requirement: Review Findings Control Phase Routing

WHEN a review is recorded,
the system SHALL append an immutable structured review cycle and preserve unresolved findings omitted by later reviews.

#### Scenario: Empty re-review cannot erase a prior finding

GIVEN a prior review contains an open high-severity finding
WHEN a later review records no finding for that ID
THEN the finding remains open
AND the workflow does not reach `done`.

### Requirement: Severe Findings Block Completion

WHEN completion is requested,
the service SHALL require a structured review state with no open findings, a reviewed source revision, and non-empty verification evidence.

#### Scenario: Missing evidence blocks completion

GIVEN a review records no open findings
AND its verification evidence is empty
WHEN the service would otherwise enter `done`
THEN the service rejects the completion.

### Requirement: Workflow Validation Blocks Unsafe Closeout

WHEN a non-trivial workflow is ready for closeout,
the validator SHALL validate structured status and review-state records rather than infer closure from free-form Markdown.

#### Scenario: Edited Markdown cannot fabricate a review

GIVEN `review_findings.md` claims there are no findings
AND no valid structured review state exists
WHEN the workflow validator validates the workspace
THEN validation fails.
