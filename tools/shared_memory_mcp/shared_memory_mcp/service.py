from __future__ import annotations

from dataclasses import asdict
from typing import Any

from .models import (
    ALLOWED_PHASE_TRANSITIONS,
    EventRecord,
    PHASES,
    SEVERITIES,
    ReviewFinding,
    WorkflowStatus,
    utc_now_iso,
)
from .store import SharedMemoryStore


class SharedMemoryService:
    def __init__(self, store: SharedMemoryStore) -> None:
        self.store = store
        self.store.ensure_layout()

    def get_context_resource(self) -> str:
        status = self.store.read_status()
        return "\n".join(
            [
                "# Shared Context Snapshot",
                "",
                f"- Phase: `{status.phase}`",
                f"- Owner: `{status.owner}`",
                f"- Change ID: `{status.change_id or 'none'}`",
                f"- Summary: {status.summary}",
                "",
                "## Current Action",
                "",
                self.store.read_current_action().strip(),
                "",
                "## Current Blockers",
                "",
                self.store.read_blockers().strip(),
            ]
        ).strip() + "\n"

    def get_tasks_resource(self) -> str:
        return self.store.read_task_board()

    def get_action_resource(self) -> str:
        return self.store.read_current_action()

    def get_review_resource(self) -> str:
        return self.store.read_review_findings()

    def append_event(
        self,
        agent: str,
        phase: str,
        kind: str,
        summary: str,
        change_id: str | None = None,
        task_id: str | None = None,
        status: str = "ok",
        severity: str = "info",
        artifacts: list[str] | None = None,
    ) -> dict[str, object]:
        self._validate_phase(phase)
        self._validate_severity(severity)
        event = EventRecord(
            ts=utc_now_iso(),
            agent=agent,
            phase=phase,
            kind=kind,
            change_id=change_id,
            task_id=task_id,
            status=status,
            severity=severity,
            summary=summary,
            artifacts=artifacts or [],
        )
        self.store.append_event(event)
        return event.to_dict()

    def update_status(
        self,
        phase: str,
        owner: str,
        summary: str,
        change_id: str | None = None,
        event_agent: str = "shared-memory-mcp",
        event_kind: str = "status_update",
    ) -> dict[str, object]:
        self._validate_phase(phase)
        current_status = self.store.read_status()
        self._validate_transition(current_status.phase, phase)
        if phase == "done":
            self._validate_done_is_unblocked()
        status = WorkflowStatus(
            phase=phase,  # type: ignore[arg-type]
            owner=owner,
            change_id=change_id,
            summary=summary,
            updated_at=utc_now_iso(),
        )
        self.store.write_status(status)
        event = self.append_event(
            agent=event_agent,
            phase=phase,
            kind=event_kind,
            change_id=change_id,
            summary=summary,
            status="ok",
            severity="info",
            artifacts=[".ai-solo/status.json"],
        )
        return {"status": status.to_dict(), "event": event}

    def advance_phase(
        self,
        phase: str,
        summary: str,
        change_id: str | None = None,
        event_agent: str = "shared-memory-mcp",
    ) -> dict[str, object]:
        owner = self._default_owner_for_phase(phase)
        return self.update_status(
            phase=phase,
            owner=owner,
            summary=summary,
            change_id=change_id,
            event_agent=event_agent,
            event_kind="phase_advanced",
        )

    def render_action(
        self,
        target_agent: str,
        focus: str,
        notes: str = "",
        change_id: str | None = None,
        task_ids: list[str] | None = None,
    ) -> dict[str, object]:
        status = self.store.read_status()
        task_list = task_ids or []
        findings_excerpt = self._open_findings_as_lines()
        lines = [
            "# Current Action",
            "",
            "## Owner",
            "",
            f"- Current owner: `{target_agent}`",
            f"- Owner meaning: {self._describe_owner_role(target_agent)}",
            f"- Current phase: `{status.phase}`",
            f"- Change ID: `{change_id or status.change_id or 'none'}`",
            "",
            "## Focus",
            "",
            focus,
        ]
        if task_list:
            lines.extend(["", "## Target Tasks", ""])
            lines.extend([f"- `{task_id}`" for task_id in task_list])
        if notes:
            lines.extend(["", "## Notes", "", notes])
        if findings_excerpt:
            lines.extend(["", "## Open Findings Snapshot", ""])
            lines.extend(findings_excerpt)
        body = "\n".join(lines).strip() + "\n"
        self.store.write_current_action(body)
        event = self.append_event(
            agent="shared-memory-mcp",
            phase=status.phase,
            kind="action_rendered",
            change_id=change_id or status.change_id,
            summary=f"Rendered current action for {target_agent}: {focus}",
            artifacts=[".ai-solo/current_action.md"],
        )
        return {"target_agent": target_agent, "action_path": str(self.store.current_action_path), "event": event}

    def record_review(
        self,
        reviewer: str,
        findings: list[dict[str, Any]],
        summary: str,
        change_id: str | None = None,
    ) -> dict[str, object]:
        normalized = [self._normalize_finding(item) for item in findings]
        markdown = self._render_review_markdown(reviewer, summary, normalized)
        self.store.write_review_findings(markdown)
        next_phase, next_owner = self._next_phase_from_findings(normalized)
        self.update_status(
            phase=next_phase,
            owner=next_owner,
            summary=summary,
            change_id=change_id,
            event_agent=reviewer,
            event_kind="review_status",
        )
        for finding in normalized:
            self.append_event(
                agent=reviewer,
                phase=next_phase,
                kind=f"review_finding:{finding.kind}",
                change_id=change_id,
                task_id=finding.task_id,
                status=finding.status,
                severity=finding.severity,
                summary=f"{finding.id} {finding.title}",
                artifacts=finding.file_refs,
            )

        if next_phase == "planning":
            focus = "Replan the change. Review found design drift that should not be patched locally."
        elif next_phase == "fix_pending":
            focus = "Fix the open review findings before running another review pass."
        else:
            focus = "No open findings remain. Confirm final status and archive the change if appropriate."

        action = self.render_action(
            target_agent=next_owner,
            focus=focus,
            notes=summary,
            change_id=change_id,
            task_ids=[finding.task_id for finding in normalized if finding.task_id],
        )
        return {
            "next_phase": next_phase,
            "next_owner": next_owner,
            "review_path": str(self.store.review_findings_path),
            "action": action,
            "findings": [asdict(finding) for finding in normalized],
        }

    def search_events(
        self,
        query: str = "",
        agent: str | None = None,
        phase: str | None = None,
        change_id: str | None = None,
        task_id: str | None = None,
        severity: str | None = None,
        kind: str | None = None,
        limit: int = 20,
    ) -> dict[str, object]:
        lowered_query = query.lower().strip()
        events = []
        for event in self.store.iter_events():
            if agent and event.agent != agent:
                continue
            if phase and event.phase != phase:
                continue
            if change_id and event.change_id != change_id:
                continue
            if task_id and event.task_id != task_id:
                continue
            if severity and event.severity != severity:
                continue
            if kind and event.kind != kind:
                continue
            if lowered_query and lowered_query not in event.summary.lower():
                continue
            events.append(event.to_dict())
            if len(events) >= limit:
                break
        return {"count": len(events), "events": events}

    def _normalize_finding(self, raw: dict[str, Any]) -> ReviewFinding:
        severity = str(raw.get("severity", "medium"))
        self._validate_severity(severity)
        return ReviewFinding(
            id=str(raw.get("id") or f"finding-{utc_now_iso()}"),
            severity=severity,
            title=str(raw.get("title") or "Untitled finding"),
            summary=str(raw.get("summary") or ""),
            status=str(raw.get("status") or "open"),
            kind=str(raw.get("kind") or "defect"),
            task_id=str(raw["task_id"]) if raw.get("task_id") else None,
            file_refs=[str(item) for item in raw.get("file_refs", [])],
            suggested_action=str(raw["suggested_action"]) if raw.get("suggested_action") else None,
        )

    def _render_review_markdown(self, reviewer: str, summary: str, findings: list[ReviewFinding]) -> str:
        lines = [
            "# Review Findings",
            "",
            f"- Reviewer: `{reviewer}`",
            f"- Summary: {summary}",
            "",
        ]
        if not findings:
            lines.extend(["No review findings recorded.", ""])
            return "\n".join(lines)

        open_findings = [item for item in findings if item.status != "closed"]
        lines.extend(
            [
                f"- Total findings: {len(findings)}",
                f"- Open findings: {len(open_findings)}",
                "",
                "## Findings",
                "",
            ]
        )
        for finding in findings:
            lines.append(finding.to_markdown())
        return "\n".join(lines).rstrip() + "\n"

    def _next_phase_from_findings(self, findings: list[ReviewFinding]) -> tuple[str, str]:
        open_findings = [item for item in findings if item.status != "closed"]
        if any(item.kind == "design_drift" for item in open_findings):
            return "planning", "solo_plan"
        if open_findings:
            return "fix_pending", "solo_fix"
        return "done", "solo_review"

    def _describe_owner_role(self, owner: str) -> str:
        role_notes = {
            "solo_plan": "The lead assistant is currently planning or replanning the change.",
            "solo_execute": "The lead assistant is currently implementing the approved plan.",
            "solo_review": "The lead assistant is currently reviewing the implementation and deciding closure.",
            "solo_fix": "The lead assistant is currently fixing recorded review findings before re-review.",
        }
        return role_notes.get(owner, "Follow the staged owner assignment recorded for the current change.")

    def _open_findings_as_lines(self) -> list[str]:
        content = self.store.read_review_findings().strip()
        if not content or content == "# Review Findings\n\nNo review findings recorded yet.":
            return []
        return [f"- {line}" for line in content.splitlines()[:8] if line.strip()]

    def _validate_phase(self, phase: str) -> None:
        if phase not in PHASES:
            raise ValueError(f"Unsupported phase: {phase}")

    def _validate_severity(self, severity: str) -> None:
        if severity not in SEVERITIES:
            raise ValueError(f"Unsupported severity: {severity}")

    def _validate_transition(self, current_phase: str, next_phase: str) -> None:
        allowed = ALLOWED_PHASE_TRANSITIONS.get(current_phase, set())
        if next_phase not in allowed:
            raise ValueError(f"Unsupported phase transition: {current_phase} -> {next_phase}")

    def _validate_done_is_unblocked(self) -> None:
        review_content = self.store.read_review_findings()
        if "No review findings recorded yet." in review_content:
            raise ValueError("Cannot mark done before a review pass is recorded.")
        open_lines = [
            line
            for line in review_content.splitlines()
            if line.strip().lower() in {"- status: `open`", "- status: `reopened`"}
        ]
        if open_lines:
            raise ValueError("Cannot mark done while review findings remain open.")

    def _default_owner_for_phase(self, phase: str) -> str:
        owner_by_phase = {
            "planning": "solo_plan",
            "approved": "solo_plan",
            "executing": "solo_execute",
            "review_pending": "solo_review",
            "fix_pending": "solo_fix",
            "done": "solo_review",
        }
        return owner_by_phase[phase]
