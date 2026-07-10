from __future__ import annotations

import json
import shutil
import uuid
from pathlib import Path

import pytest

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
                "revision": 0,
            }
        ),
        encoding="utf-8",
    )
    (ai_solo / "events.jsonl").write_text("", encoding="utf-8")
    (ai_solo / "plan.md").write_text(
        "---\nchange_id: add-shared-memory\nrisk_level: standard\nopenspec_required: false\n---\n\n# Working Plan\n",
        encoding="utf-8",
    )
    (ai_solo / "task_board.md").write_text("# Task Board\n\n- [ ] task-1\n", encoding="utf-8")
    (ai_solo / "current_action.md").write_text("# Current Action\n\nInitial action.\n", encoding="utf-8")
    (ai_solo / "review_findings.md").write_text("# Review Findings\n", encoding="utf-8")
    (ai_solo / "blockers.md").write_text("# Blockers\n\nNone.\n", encoding="utf-8")
    return SharedMemoryService(SharedMemoryStore(root))


def test_append_event_persists_jsonl() -> None:
    workspace = make_temp_dir("codex_test_ws_append_")
    try:
        service = seed_workspace(workspace)
        event = service.append_event("codex", "planning", "plan_created", "Created a plan.", artifacts=["plan.md"])
        assert event["agent"] == "codex"
        assert len((workspace / ".ai-solo" / "events.jsonl").read_text(encoding="utf-8").splitlines()) == 1
    finally:
        shutil.rmtree(workspace, ignore_errors=True)


def test_execution_rejects_incomplete_plan_before_status_write() -> None:
    workspace = make_temp_dir("codex_test_ws_gate_")
    try:
        service = seed_workspace(workspace, phase="planning", owner="solo_plan")
        (workspace / ".ai-solo" / "plan.md").write_text("# Working Plan\nTBD\n", encoding="utf-8")
        with pytest.raises(ValueError, match="incomplete plan"):
            service.update_status("executing", "solo_execute", "Start.", expected_revision=0, change_id="add-shared-memory")
        assert service.store.read_status().phase == "planning"
    finally:
        shutil.rmtree(workspace, ignore_errors=True)


def test_update_status_rejects_stale_revision() -> None:
    workspace = make_temp_dir("codex_test_ws_revision_")
    try:
        service = seed_workspace(workspace, phase="planning", owner="solo_plan")
        service.update_status("approved", "solo_plan", "Approved.", expected_revision=0, change_id="add-shared-memory")
        with pytest.raises(ValueError, match="revision conflict"):
            service.update_status("executing", "solo_execute", "Start.", expected_revision=0, change_id="add-shared-memory")
    finally:
        shutil.rmtree(workspace, ignore_errors=True)


def test_update_status_rejects_owner_mismatch() -> None:
    workspace = make_temp_dir("codex_test_ws_owner_")
    try:
        service = seed_workspace(workspace, phase="planning", owner="solo_plan")
        with pytest.raises(ValueError, match="not allowed"):
            service.update_status("approved", "solo_execute", "Wrong owner.", expected_revision=0, change_id="add-shared-memory")
    finally:
        shutil.rmtree(workspace, ignore_errors=True)


def test_empty_rereview_cannot_erase_open_finding() -> None:
    workspace = make_temp_dir("codex_test_ws_review_history_")
    try:
        service = seed_workspace(workspace)
        first = service.record_review(
            reviewer="solo_review",
            summary="Found a regression.",
            findings=[{"id": "RV-001", "severity": "high", "title": "Regression", "summary": "Retry skips validation."}],
            expected_revision=0,
            reviewed_revision="abc123",
            evidence=["python -m pytest"],
            change_id="add-shared-memory",
        )
        assert first["next_phase"] == "fix_pending"
        service.update_status("review_pending", "solo_review", "Ready to re-review.", expected_revision=1)
        second = service.record_review(
            reviewer="solo_review",
            summary="No newly observed findings.",
            findings=[],
            expected_revision=2,
            reviewed_revision="def456",
            evidence=["python -m pytest"],
        )
        assert second["next_phase"] == "fix_pending"
        assert second["findings"][0]["id"] == "RV-001"
        assert second["findings"][0]["status"] == "open"
        assert len((workspace / ".ai-solo" / "review_history.jsonl").read_text(encoding="utf-8").splitlines()) == 2
    finally:
        shutil.rmtree(workspace, ignore_errors=True)


def test_review_requires_evidence_and_revision() -> None:
    workspace = make_temp_dir("codex_test_ws_evidence_")
    try:
        service = seed_workspace(workspace)
        with pytest.raises(ValueError, match="source revision"):
            service.record_review("solo_review", [], "No findings.", 0, "", ["pytest"])
        with pytest.raises(ValueError, match="verification evidence"):
            service.record_review("solo_review", [], "No findings.", 0, "abc", [])
    finally:
        shutil.rmtree(workspace, ignore_errors=True)


def test_review_rejects_unknown_finding_status() -> None:
    workspace = make_temp_dir("codex_test_ws_finding_status_")
    try:
        service = seed_workspace(workspace)
        with pytest.raises(ValueError, match="Unsupported finding status"):
            service.record_review(
                "solo_review",
                [{"id": "RV-001", "severity": "medium", "title": "Bad status", "summary": "No.", "status": "waived"}],
                "Invalid finding.",
                0,
                "abc",
                ["pytest"],
            )
    finally:
        shutil.rmtree(workspace, ignore_errors=True)


def test_review_must_start_from_review_pending() -> None:
    workspace = make_temp_dir("codex_test_ws_review_phase_")
    try:
        service = seed_workspace(workspace, phase="planning", owner="solo_plan")
        with pytest.raises(ValueError, match="review_pending"):
            service.record_review("solo_review", [], "No findings.", 0, "abc", ["pytest"])
    finally:
        shutil.rmtree(workspace, ignore_errors=True)


def test_closed_finding_with_evidence_allows_done() -> None:
    workspace = make_temp_dir("codex_test_ws_close_")
    try:
        service = seed_workspace(workspace)
        service.record_review(
            "solo_review",
            [{"id": "RV-001", "severity": "high", "title": "Regression", "summary": "Retry skips validation."}],
            "Found a regression.",
            0,
            "abc123",
            ["python -m pytest"],
        )
        service.update_status("review_pending", "solo_review", "Ready to re-review.", expected_revision=1)
        result = service.record_review(
            "solo_review",
            [{"id": "RV-001", "severity": "high", "title": "Regression", "summary": "Fixed retry validation and added coverage.", "status": "closed"}],
            "Regression fixed.",
            2,
            "def456",
            ["python -m pytest", "python scripts/validate_workflow.py --workspace ."],
        )
        assert result["next_phase"] == "done"
        assert result["status"]["revision"] == 3
    finally:
        shutil.rmtree(workspace, ignore_errors=True)
