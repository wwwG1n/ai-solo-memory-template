# Shared Memory Workflow Specification

## Capability

The repository SHALL provide a file-backed workflow memory layer so Codex planning, implementation, review, self-fix, validation, and recovery context survive new chats and new sessions.

### Requirement: Shared Active Workflow Memory

WHEN Codex begins substantive work,
the system SHALL expose the active workflow state through `.ai-solo/`.

#### Scenario: Read current phase and current action
GIVEN a project using this template
WHEN Codex reads `.ai-solo/status.json` and `.ai-solo/current_action.md`
THEN Codex can determine the current phase and next required action

### Requirement: Plan Artifact Exists Before Execution

WHEN the workflow is about to enter implementation,
the system SHALL require a saved planning artifact first.

#### Scenario: Execution follows plan artifact
GIVEN a non-trivial requested change
WHEN Codex begins production code edits
THEN `.ai-solo/plan.md` already exists
AND `status.json.execution_gate` documents the plan-first policy

### Requirement: Workflow Phase Transitions Are Controlled

WHEN the shared-memory service updates workflow status,
the system SHALL reject unsupported phase transitions.

#### Scenario: Planning cannot jump to done
GIVEN the workflow phase is `planning`
WHEN a status update attempts to set the phase to `done`
THEN the service rejects the update

### Requirement: Review Findings Control Phase Routing

WHEN a review is recorded,
the system SHALL update the next workflow phase based on the open findings.

#### Scenario: Open finding requires self-fix
GIVEN a recorded review with an open defect finding
WHEN the shared-memory service processes the review
THEN the next phase becomes `fix_pending`
AND the next owner becomes `solo_fix`

#### Scenario: Design drift requires replanning
GIVEN a recorded review with an open `design_drift` finding
WHEN the shared-memory service processes the review
THEN the next phase becomes `planning`
AND the next owner becomes `solo_plan`

### Requirement: Severe Findings Block Completion

WHEN any open finding has severity `high` or `critical`,
the system SHALL prevent the workflow from reaching `done`.

#### Scenario: High severity finding blocks completion
GIVEN a review containing an open `high` severity finding
WHEN the next phase is computed
THEN the system does not set the phase to `done`

### Requirement: Workflow Validation Blocks Unsafe Closeout

WHEN a non-trivial workflow is ready for closeout,
the system SHALL provide a validation command that checks machine-readable workflow state.

#### Scenario: Done requires recorded review
GIVEN the workflow phase is `done`
AND `.ai-solo/review_findings.md` still says no review has been recorded yet
WHEN `scripts/validate_workflow.py` validates the workspace
THEN validation fails

#### Scenario: Formal plans require OpenSpec artifacts
GIVEN `.ai-solo/plan.md` sets `risk_level: formal`
AND `.ai-solo/plan.md` sets `openspec_required: true`
WHEN the expected proposal or tasks file is missing
THEN validation fails
