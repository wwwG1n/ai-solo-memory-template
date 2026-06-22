from __future__ import annotations

import json
import shutil
import uuid
from pathlib import Path

from shared_memory_mcp.service import SharedMemoryService
from shared_memory_mcp.store import SharedMemoryStore


WORKSPACE_ROOT = Path(__file__).resolve().parents[1]


def make_temp_dir(prefix: str) -> Path:
    path = WORKSPACE_ROOT / f"{prefix}{uuid.uuid4().hex[:8]}"
    path.mkdir(parents=True, exist_ok=False)
    return path


def seed_workspace(root: Path, phase: str = "review_pending", owner: str = "solo_review") -> SharedMemoryService:
    ai_solo = root / ".ai-solo"
    ai_solo.mkdir(parents=True, exist_ok=True)
    (root / "AI_CONTEXT.md").write_text("# AI Context Journal\n", encoding="utf-8")
    (ai_solo / "status.json").write_text(
        json.dumps(
            {
                "phase": phase,
                "owner": owner,
                "change_id": "add-shared-memory",
                "summary": "Ready for review.",
                "updated_at": "2026-05-17T00:00:00Z",
                "execution_gate": "plan_then_execute_same_assistant",
            }
        ),
        encoding="utf-8",
    )
    (ai_solo / "events.jsonl").write_text("", encoding="utf-8")
    (ai_solo / "plan.md").write_text("# Working Plan\n", encoding="utf-8")
    (ai_solo / "task_board.md").write_text("# Task Board\n\n- [ ] task-1\n", encoding="utf-8")
    (ai_solo / "current_action.md").write_text("# Current Action\n\nInitial action.\n", encoding="utf-8")
    (ai_solo / "review_findings.md").write_text("# Review Findings\n\nNo review findings recorded yet.\n", encoding="utf-8")
    (ai_solo / "blockers.md").write_text("# Blockers\n\nNone.\n", encoding="utf-8")
    return SharedMemoryService(SharedMemoryStore(root))


def test_append_event_persists_jsonl() -> None:
    workspace = make_temp_dir("codex_test_ws_append_")
    try:
        service = seed_workspace(workspace)
        event = service.append_event(
            agent="codex",
            phase="planning",
            kind="plan_created",
            summary="Created a plan.",
            severity="info",
            artifacts=["plan.md"],
        )

        assert event["agent"] == "codex"
        lines = (workspace / ".ai-solo" / "events.jsonl").read_text(encoding="utf-8").splitlines()
        assert len(lines) == 1
        payload = json.loads(lines[0])
        assert payload["kind"] == "plan_created"
        assert payload["artifacts"] == ["plan.md"]
    finally:
        shutil.rmtree(workspace, ignore_errors=True)


def test_update_status_rewrites_status_file() -> None:
    workspace = make_temp_dir("codex_test_ws_status_")
    try:
        service = seed_workspace(workspace, phase="planning", owner="solo_plan")
        result = service.update_status(
            phase="executing",
            owner="solo_execute",
            summary="Execution started.",
            change_id="add-shared-memory",
        )

        status_payload = json.loads((workspace / ".ai-solo" / "status.json").read_text(encoding="utf-8"))
        assert status_payload["phase"] == "executing"
        assert status_payload["owner"] == "solo_execute"
        assert result["status"]["change_id"] == "add-shared-memory"
    finally:
        shutil.rmtree(workspace, ignore_errors=True)


def test_update_status_rejects_invalid_phase_transition() -> None:
    workspace = make_temp_dir("codex_test_ws_bad_transition_")
    try:
        service = seed_workspace(workspace, phase="planning", owner="solo_plan")

        try:
            service.update_status(
                phase="done",
                owner="solo_review",
                summary="Trying to skip the workflow.",
                change_id="add-shared-memory",
            )
        except ValueError as exc:
            assert "Unsupported phase transition" in str(exc)
        else:
            raise AssertionError("Expected invalid transition to be rejected")
    finally:
        shutil.rmtree(workspace, ignore_errors=True)


def test_record_review_routes_fix_pending_for_open_findings() -> None:
    workspace = make_temp_dir("codex_test_ws_fix_")
    try:
        service = seed_workspace(workspace)
        result = service.record_review(
            reviewer="solo_review",
            summary="Found a regression and missing test.",
            findings=[
                {
                    "id": "RV-001",
                    "severity": "high",
                    "title": "Regression on retry path",
                    "summary": "The retry path now skips validation.",
                    "task_id": "task-2",
                    "file_refs": ["backend/service.py:42"],
                }
            ],
            change_id="add-shared-memory",
        )

        status_payload = json.loads((workspace / ".ai-solo" / "status.json").read_text(encoding="utf-8"))
        current_action = (workspace / ".ai-solo" / "current_action.md").read_text(encoding="utf-8")
        findings = (workspace / ".ai-solo" / "review_findings.md").read_text(encoding="utf-8")

        assert result["next_phase"] == "fix_pending"
        assert status_payload["phase"] == "fix_pending"
        assert status_payload["owner"] == "solo_fix"
        assert "solo_fix" in current_action
        assert "RV-001" in findings
    finally:
        shutil.rmtree(workspace, ignore_errors=True)


def test_record_review_routes_planning_for_design_drift() -> None:
    workspace = make_temp_dir("codex_test_ws_plan_")
    try:
        service = seed_workspace(workspace)
        result = service.record_review(
            reviewer="solo_review",
            summary="Execution drifted away from the approved design.",
            findings=[
                {
                    "id": "RV-010",
                    "severity": "medium",
                    "title": "Design drift",
                    "summary": "The implementation no longer follows the approved data flow.",
                    "kind": "design_drift",
                }
            ],
            change_id="add-shared-memory",
        )

        status_payload = json.loads((workspace / ".ai-solo" / "status.json").read_text(encoding="utf-8"))
        assert result["next_phase"] == "planning"
        assert status_payload["phase"] == "planning"
        assert status_payload["owner"] == "solo_plan"
    finally:
        shutil.rmtree(workspace, ignore_errors=True)


def test_search_events_filters_by_query_and_severity() -> None:
    workspace = make_temp_dir("codex_test_ws_search_")
    try:
        service = seed_workspace(workspace)
        service.append_event(
            agent="codex",
            phase="planning",
            kind="plan_created",
            summary="Create shared memory plan.",
            severity="info",
        )
        service.append_event(
            agent="solo_review",
            phase="fix_pending",
            kind="review_finding:defect",
            summary="Critical auth regression.",
            severity="critical",
        )

        result = service.search_events(query="auth", severity="critical")

        assert result["count"] == 1
        assert result["events"][0]["summary"] == "Critical auth regression."
    finally:
        shutil.rmtree(workspace, ignore_errors=True)
