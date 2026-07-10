from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path


VALID_PHASES = {"planning", "approved", "executing", "review_pending", "fix_pending", "done"}
ACTIVE_PHASES = {"approved", "executing", "review_pending", "fix_pending", "done"}
VALID_RISK_LEVELS = {"trivial", "standard", "formal"}
FINDING_STATUSES = {"open", "reopened", "closed"}
EXPECTED_OWNER = {
    "planning": "solo_plan",
    "approved": "solo_plan",
    "executing": "solo_execute",
    "review_pending": "solo_review",
    "fix_pending": "solo_fix",
    "done": "solo_review",
}
HANDOFF_GLOB = "COLDSTART_HANDOFF_*.md"


@dataclass(frozen=True)
class WorkflowIssue:
    level: str
    code: str
    message: str


def newest_handoff_path(workspace: Path) -> Path | None:
    candidates = sorted((path for path in workspace.glob(HANDOFF_GLOB) if path.is_file()), key=lambda path: path.stat().st_mtime)
    return candidates[-1] if candidates else None


def parse_status(workspace: Path) -> tuple[dict[str, object] | None, list[WorkflowIssue]]:
    path = workspace / ".ai-solo" / "status.json"
    if not path.exists():
        return None, [WorkflowIssue("error", "status.missing", "Missing .ai-solo/status.json")]
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return None, [WorkflowIssue("error", "status.invalid_json", f"Invalid status JSON: {exc}")]
    phase = str(payload.get("phase") or "")
    if phase not in VALID_PHASES:
        return payload, [WorkflowIssue("error", "status.invalid_phase", f"Unsupported workflow phase: {phase}")]
    if payload.get("owner") != EXPECTED_OWNER[phase]:
        return payload, [WorkflowIssue("error", "status.invalid_owner", f"Owner must be {EXPECTED_OWNER[phase]!r} for phase {phase!r}")]
    revision = payload.get("revision", 0)
    if not isinstance(revision, int) or revision < 0:
        return payload, [WorkflowIssue("error", "status.invalid_revision", "status.json revision must be a non-negative integer")]
    return payload, []


def parse_frontmatter(content: str) -> dict[str, str]:
    lines = content.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}
    metadata: dict[str, str] = {}
    for line in lines[1:]:
        if line.strip() == "---":
            break
        if ":" in line:
            key, value = line.split(":", 1)
            metadata[key.strip()] = value.strip().strip('"').strip("'")
    return metadata


def parse_datetime_value(raw: str) -> datetime | None:
    raw = raw.strip()
    if not raw:
        return None
    normalized = raw.replace("Z", "+00:00")
    try:
        parsed = datetime.fromisoformat(normalized)
    except ValueError:
        try:
            parsed = datetime.fromisoformat(normalized.replace(" ", "T", 1))
        except ValueError:
            return None
    return parsed.replace(tzinfo=timezone.utc) if parsed.tzinfo is None else parsed


def last_updated_from_markdown(path: Path) -> datetime | None:
    if not path.exists():
        return None
    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if stripped.startswith("- Last updated:"):
            return parse_datetime_value(stripped.split(":", 1)[1].strip())
    return None


def is_truthy(raw: str | None) -> bool:
    return (raw or "").lower() in {"true", "yes", "1"}


def validate_plan(workspace: Path, phase: str, change_id: str | None) -> list[WorkflowIssue]:
    path = workspace / ".ai-solo" / "plan.md"
    if not path.exists():
        return [WorkflowIssue("error", "plan.missing", "Missing .ai-solo/plan.md")]
    content = path.read_text(encoding="utf-8")
    metadata = parse_frontmatter(content)
    issues: list[WorkflowIssue] = []
    risk_level = metadata.get("risk_level")
    if risk_level not in VALID_RISK_LEVELS:
        issues.append(WorkflowIssue("error", "plan.invalid_risk_level", "Plan must declare a valid risk_level."))
    if phase in ACTIVE_PHASES and "TBD" in content:
        issues.append(WorkflowIssue("error", "plan.placeholder", "Plan still contains TBD placeholders after leaving planning."))
    if phase in ACTIVE_PHASES and metadata.get("change_id") != change_id:
        issues.append(WorkflowIssue("error", "plan.change_id_mismatch", "Plan change_id must match status.json change_id."))
    openspec_required = is_truthy(metadata.get("openspec_required"))
    if risk_level == "formal" and not openspec_required:
        issues.append(WorkflowIssue("error", "plan.formal_without_openspec", "Formal changes must set openspec_required: true."))
    if openspec_required:
        plan_change_id = metadata.get("change_id")
        if not plan_change_id:
            issues.append(WorkflowIssue("error", "openspec.change_id_missing", "OpenSpec-gated plans must define change_id."))
        else:
            proposal = workspace / "spec" / "changes" / plan_change_id / "proposal.md"
            tasks = workspace / "spec" / "changes" / plan_change_id / "tasks.md"
            if not proposal.exists():
                issues.append(WorkflowIssue("error", "openspec.proposal_missing", f"Missing {proposal}"))
            if not tasks.exists():
                issues.append(WorkflowIssue("error", "openspec.tasks_missing", f"Missing {tasks}"))
    return issues


def validate_review(workspace: Path, phase: str) -> list[WorkflowIssue]:
    if phase != "done":
        return []
    state_path = workspace / ".ai-solo" / "review_state.json"
    history_path = workspace / ".ai-solo" / "review_history.jsonl"
    if not state_path.exists():
        return [WorkflowIssue("error", "review.state_missing", "Done workflows require .ai-solo/review_state.json")]
    if not history_path.exists() or not history_path.read_text(encoding="utf-8").strip():
        return [WorkflowIssue("error", "review.history_missing", "Done workflows require append-only review history.")]
    try:
        state = json.loads(state_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return [WorkflowIssue("error", "review.state_invalid_json", f"Invalid review state JSON: {exc}")]
    issues: list[WorkflowIssue] = []
    if not state.get("last_review_id"):
        issues.append(WorkflowIssue("error", "review.not_recorded", "Cannot mark done before recording a structured review."))
    if not str(state.get("reviewed_revision") or "").strip():
        issues.append(WorkflowIssue("error", "review.revision_missing", "Done workflow review must identify the reviewed source revision."))
    evidence = state.get("evidence")
    if not isinstance(evidence, list) or not evidence or not all(str(item).strip() for item in evidence):
        issues.append(WorkflowIssue("error", "review.evidence_missing", "Done workflow review must include verification evidence."))
    findings = state.get("findings")
    if not isinstance(findings, list):
        issues.append(WorkflowIssue("error", "review.findings_invalid", "Structured review findings must be a list."))
    else:
        for finding in findings:
            if not isinstance(finding, dict) or finding.get("status") not in FINDING_STATUSES:
                issues.append(WorkflowIssue("error", "review.finding_invalid", "Review finding has an invalid status."))
                break
        if any(isinstance(finding, dict) and finding.get("status") != "closed" for finding in findings):
            issues.append(WorkflowIssue("error", "review.open_findings", "Cannot mark done while structured findings remain open."))
    return issues


def validate_memory_freshness(workspace: Path, status_updated_at: object, phase: str) -> list[WorkflowIssue]:
    status_dt = parse_datetime_value(str(status_updated_at or ""))
    if not status_dt:
        return [WorkflowIssue("warning", "status.updated_at_unparseable", "Could not parse status.json updated_at.")]
    issues: list[WorkflowIssue] = []
    paths = [workspace / "AI_CONTEXT.md"]
    handoff_path = newest_handoff_path(workspace)
    if handoff_path is not None:
        paths.append(handoff_path)
    elif phase in ACTIVE_PHASES:
        issues.append(WorkflowIssue("error", "handoff.missing", "Missing COLDSTART_HANDOFF_*.md for an active workflow."))
    for path in paths:
        last_updated = last_updated_from_markdown(path)
        if last_updated is None:
            issues.append(WorkflowIssue("error" if phase in ACTIVE_PHASES else "warning", "memory.last_updated_missing", f"Missing or invalid Last updated in {path}"))
        elif last_updated < status_dt:
            issues.append(WorkflowIssue("error" if phase in ACTIVE_PHASES else "warning", "memory.stale", f"{path.name} is older than .ai-solo/status.json; refresh durable memory before closing."))
    return issues


def validate_events(workspace: Path, phase: str) -> list[WorkflowIssue]:
    path = workspace / ".ai-solo" / "events.jsonl"
    if not path.exists():
        return [WorkflowIssue("error", "events.missing", "Missing .ai-solo/events.jsonl")]
    if phase == "done" and not path.read_text(encoding="utf-8").strip():
        return [WorkflowIssue("error", "events.empty_done", "Done workflows must include at least one event record.")]
    return []


def validate_workspace(workspace: Path) -> list[WorkflowIssue]:
    workspace = workspace.resolve()
    status, issues = parse_status(workspace)
    if status is None:
        return issues
    phase = str(status["phase"])
    issues.extend(validate_plan(workspace, phase, str(status.get("change_id") or "") or None))
    issues.extend(validate_review(workspace, phase))
    issues.extend(validate_memory_freshness(workspace, status.get("updated_at"), phase))
    issues.extend(validate_events(workspace, phase))
    return issues


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate ai-solo/Codex workflow state.")
    parser.add_argument("--workspace", type=Path, default=Path("."), help="Workspace root to validate.")
    args = parser.parse_args()
    issues = validate_workspace(args.workspace)
    if not issues:
        print("Workflow validation passed.")
        return 0
    for issue in issues:
        print(f"{issue.level.upper()} {issue.code}: {issue.message}")
    return 1 if any(issue.level == "error" for issue in issues) else 0


if __name__ == "__main__":
    sys.exit(main())
