from __future__ import annotations

import json
import shutil
import uuid
from pathlib import Path

from scripts.validate_workflow import validate_workspace


WORKSPACE_ROOT = Path(__file__).resolve().parents[1]


def make_temp_dir(prefix: str) -> Path:
    path = WORKSPACE_ROOT / f"{prefix}{uuid.uuid4().hex[:8]}"
    path.mkdir(parents=True, exist_ok=False)
    return path


def seed_workspace(root: Path, phase: str = "planning") -> Path:
    ai_solo = root / ".ai-solo"
    ai_solo.mkdir(parents=True, exist_ok=True)
    (root / "AI_CONTEXT.md").write_text(
        "# AI Context Journal\n\n- Last updated: 2026-05-17 00:00:00 +00:00\n",
        encoding="utf-8",
    )
    (ai_solo / "status.json").write_text(
        json.dumps(
            {
                "phase": phase,
                "owner": "solo_plan" if phase == "planning" else "solo_review",
                "change_id": "demo-change",
                "summary": "Workflow state.",
                "updated_at": "2026-05-17T00:00:00Z",
                "execution_gate": "plan_then_execute_same_assistant",
            }
        ),
        encoding="utf-8",
    )
    (ai_solo / "plan.md").write_text(
        "---\nchange_id: demo-change\nrisk_level: standard\nopenspec_required: false\n---\n\n# Working Plan\n",
        encoding="utf-8",
    )
    (ai_solo / "review_findings.md").write_text(
        "# Review Findings\n\nNo review findings recorded yet.\n",
        encoding="utf-8",
    )
    (ai_solo / "events.jsonl").write_text("", encoding="utf-8")
    return root


def test_validate_workspace_allows_planning_bootstrap_state() -> None:
    workspace = seed_workspace(make_temp_dir("codex_test_validate_planning_"))
    try:
        issues = validate_workspace(workspace)
        assert not [issue for issue in issues if issue.level == "error"]
    finally:
        shutil.rmtree(workspace, ignore_errors=True)


def test_validate_workspace_rejects_done_without_recorded_review() -> None:
    workspace = seed_workspace(make_temp_dir("codex_test_validate_done_"), phase="done")
    try:
        (workspace / "COLDSTART_HANDOFF_20260517.md").write_text(
            "# Project Cold-Start Handoff\n\n- Last updated: 2026-05-17 00:00:00 +00:00\n",
            encoding="utf-8",
        )
        (workspace / ".ai-solo" / "events.jsonl").write_text(
            json.dumps({"kind": "status_update"}) + "\n",
            encoding="utf-8",
        )

        issues = validate_workspace(workspace)

        assert any(issue.code == "review.not_recorded" for issue in issues)
    finally:
        shutil.rmtree(workspace, ignore_errors=True)


def test_validate_workspace_requires_openspec_files_for_formal_plan() -> None:
    workspace = seed_workspace(make_temp_dir("codex_test_validate_openspec_"), phase="executing")
    try:
        (workspace / "COLDSTART_HANDOFF_20260517.md").write_text(
            "# Project Cold-Start Handoff\n\n- Last updated: 2026-05-17 00:00:00 +00:00\n",
            encoding="utf-8",
        )
        (workspace / ".ai-solo" / "plan.md").write_text(
            "---\nchange_id: demo-change\nrisk_level: formal\nopenspec_required: true\n---\n\n# Working Plan\n",
            encoding="utf-8",
        )

        issues = validate_workspace(workspace)

        codes = {issue.code for issue in issues}
        assert "openspec.proposal_missing" in codes
        assert "openspec.tasks_missing" in codes
    finally:
        shutil.rmtree(workspace, ignore_errors=True)
