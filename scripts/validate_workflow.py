from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path


VALID_PHASES = {"planning", "approved", "executing", "review_pending", "fix_pending", "done"}
ACTIVE_PHASES = {"approved", "executing", "review_pending", "fix_pending", "done"}
VALID_RISK_LEVELS = {"trivial", "standard", "formal"}
HANDOFF_GLOB = "COLDSTART_HANDOFF_*.md"


@dataclass(frozen=True)
class WorkflowIssue:
    level: str
    code: str
    message: str


def newest_handoff_path(workspace: Path) -> Path | None:
    candidates = sorted(path for path in workspace.glob(HANDOFF_GLOB) if path.is_file())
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
    return payload, []


def parse_frontmatter(content: str) -> dict[str, str]:
    lines = content.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}
    metadata: dict[str, str] = {}
    for line in lines[1:]:
        if line.strip() == "---":
            break
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        metadata[key.strip()] = value.strip().strip('"').strip("'")
    return metadata


def parse_datetime_value(raw: str) -> datetime | None:
    raw = raw.strip()
    if not raw:
        return None
    normalized = raw.replace("Z", "+00:00")
    try:
        return datetime.fromisoformat(normalized)
    except ValueError:
        pass
    try:
        return datetime.fromisoformat(normalized.replace(" ", "T", 1))
    except ValueError:
        return None


def last_updated_from_markdown(path: Path) -> datetime | None:
    if not path.exists():
        return None
    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if stripped.startswith("- Last updated:"):
            raw = stripped.split(":", 1)[1].strip()
            return parse_datetime_value(raw)
    return None


def is_truthy(raw: str | None) -> bool:
    return (raw or "").lower() in {"true", "yes", "1"}


def validate_plan(workspace: Path, phase: str) -> list[WorkflowIssue]:
    issues: list[WorkflowIssue] = []
    path = workspace / ".ai-solo" / "plan.md"
    if not path.exists():
        return [WorkflowIssue("error", "plan.missing", "Missing .ai-solo/plan.md")]

    content = path.read_text(encoding="utf-8")
    metadata = parse_frontmatter(content)
    risk_level = metadata.get("risk_level")
    if risk_level and risk_level not in VALID_RISK_LEVELS:
        issues.append(
            WorkflowIssue(
                "error",
                "plan.invalid_risk_level",
                f"Invalid risk_level {risk_level!r}; expected one of {sorted(VALID_RISK_LEVELS)}",
            )
        )
    if phase in ACTIVE_PHASES and "TBD" in content:
        issues.append(
            WorkflowIssue(
                "error",
                "plan.placeholder",
                "Plan still contains TBD placeholders after leaving planning.",
            )
        )

    openspec_required = is_truthy(metadata.get("openspec_required"))
    if risk_level == "formal" and not openspec_required:
        issues.append(
            WorkflowIssue(
                "error",
                "plan.formal_without_openspec",
                "Formal changes must set openspec_required: true in .ai-solo/plan.md.",
            )
        )
    if openspec_required:
        change_id = metadata.get("change_id")
        if not change_id:
            issues.append(
                WorkflowIssue(
                    "error",
                    "openspec.change_id_missing",
                    "OpenSpec-gated plans must define change_id in .ai-solo/plan.md frontmatter.",
                )
            )
        else:
            proposal = workspace / "spec" / "changes" / change_id / "proposal.md"
            tasks = workspace / "spec" / "changes" / change_id / "tasks.md"
            if not proposal.exists():
                issues.append(WorkflowIssue("error", "openspec.proposal_missing", f"Missing {proposal}"))
            if not tasks.exists():
                issues.append(WorkflowIssue("error", "openspec.tasks_missing", f"Missing {tasks}"))
    return issues


def review_has_open_findings(content: str) -> bool:
    return any(
        line.strip().lower() in {"- status: `open`", "- status: `reopened`"}
        for line in content.splitlines()
    )


def validate_review(workspace: Path, phase: str) -> list[WorkflowIssue]:
    issues: list[WorkflowIssue] = []
    path = workspace / ".ai-solo" / "review_findings.md"
    if not path.exists():
        return [WorkflowIssue("error", "review.missing", "Missing .ai-solo/review_findings.md")]
    content = path.read_text(encoding="utf-8")
    if phase == "done" and "No review findings recorded yet." in content:
        issues.append(WorkflowIssue("error", "review.not_recorded", "Cannot mark done before recording a review pass."))
    if phase == "done" and review_has_open_findings(content):
        issues.append(WorkflowIssue("error", "review.open_findings", "Cannot mark done while review findings remain open."))
    return issues


def validate_memory_freshness(workspace: Path, status_updated_at: object, phase: str) -> list[WorkflowIssue]:
    status_dt = parse_datetime_value(str(status_updated_at or ""))
    if not status_dt:
        return [WorkflowIssue("warning", "status.updated_at_unparseable", "Could not parse status.json updated_at.")]

    issues: list[WorkflowIssue] = []
    ai_context_path = workspace / "AI_CONTEXT.md"
    handoff_path = newest_handoff_path(workspace)
    paths = [ai_context_path]
    if handoff_path is not None:
        paths.append(handoff_path)
    elif phase in ACTIVE_PHASES:
        issues.append(WorkflowIssue("error", "handoff.missing", "Missing COLDSTART_HANDOFF_*.md for an active workflow."))

    for path in paths:
        last_updated = last_updated_from_markdown(path)
        if last_updated is None:
            level = "error" if phase in ACTIVE_PHASES else "warning"
            issues.append(WorkflowIssue(level, "memory.last_updated_missing", f"Missing or invalid Last updated in {path}"))
            continue
        if last_updated < status_dt:
            level = "error" if phase in ACTIVE_PHASES else "warning"
            issues.append(
                WorkflowIssue(
                    level,
                    "memory.stale",
                    f"{path.name} is older than .ai-solo/status.json; refresh durable memory before closing.",
                )
            )
    return issues


def validate_events(workspace: Path, phase: str) -> list[WorkflowIssue]:
    path = workspace / ".ai-solo" / "events.jsonl"
    if not path.exists():
        return [WorkflowIssue("error", "events.missing", "Missing .ai-solo/events.jsonl")]
    lines = [line for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    if phase == "done" and not lines:
        return [WorkflowIssue("error", "events.empty_done", "Done workflows must include at least one event record.")]
    return []


def validate_workspace(workspace: Path) -> list[WorkflowIssue]:
    workspace = workspace.resolve()
    status, issues = parse_status(workspace)
    if status is None:
        return issues
    phase = str(status["phase"])
    issues.extend(validate_plan(workspace, phase))
    issues.extend(validate_review(workspace, phase))
    issues.extend(validate_memory_freshness(workspace, status.get("updated_at"), phase))
    issues.extend(validate_events(workspace, phase))
    return issues


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Validate ai-solo/Codex workflow state.")
    parser.add_argument("--workspace", type=Path, default=Path("."), help="Workspace root to validate.")
    return parser


def main() -> int:
    args = build_parser().parse_args()
    issues = validate_workspace(args.workspace)
    if not issues:
        print("Workflow validation passed.")
        return 0

    for issue in issues:
        print(f"{issue.level.upper()} {issue.code}: {issue.message}")
    return 1 if any(issue.level == "error" for issue in issues) else 0


if __name__ == "__main__":
    sys.exit(main())
