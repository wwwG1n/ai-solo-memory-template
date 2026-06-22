from __future__ import annotations

import json
import shutil
import uuid
from pathlib import Path

from scripts.bootstrap_project import (
    bootstrap_workspace,
    detect_python_bin,
    render_codex_mcp_config,
    render_codex_stdio_config,
    should_use_openspec,
)


WORKSPACE_ROOT = Path(__file__).resolve().parents[1]


def make_temp_dir(prefix: str) -> Path:
    path = WORKSPACE_ROOT / f"{prefix}{uuid.uuid4().hex[:8]}"
    path.mkdir(parents=True, exist_ok=False)
    return path


def create_workspace(root: Path) -> Path:
    (root / ".ai-solo").mkdir(parents=True, exist_ok=True)
    (root / "AI_CONTEXT.md").write_text(
        "# AI Context Journal\n\n"
        "- Context created: 2026-05-17 00:00:00 +00:00\n"
        "- Last updated: 2026-05-17 00:00:00 +00:00\n"
        "- Workspace root: `REPLACE_WITH_PROJECT_ROOT`\n",
        encoding="utf-8",
    )
    (root / ".ai-solo" / "status.json").write_text(
        json.dumps(
            {
                "phase": "planning",
                "owner": "solo_plan",
                "change_id": None,
                "summary": "Bootstrap state.",
                "updated_at": "2026-05-17T00:00:00Z",
                "execution_gate": "plan_then_execute_same_assistant",
            }
        ),
        encoding="utf-8",
    )
    (root / ".ai-solo" / "current_action.md").write_text("# Current Action\n", encoding="utf-8")
    (root / ".ai-solo" / "plan.md").write_text("# Working Plan\n", encoding="utf-8")
    return root


def test_should_use_openspec_flags_medium_and_large_changes() -> None:
    assert should_use_openspec(
        new_feature=False,
        touches_api_or_schema=False,
        production_files_touched=4,
        estimated_minutes=20,
    )
    assert should_use_openspec(
        new_feature=False,
        touches_api_or_schema=True,
        production_files_touched=1,
        estimated_minutes=20,
    )
    assert not should_use_openspec(
        new_feature=False,
        touches_api_or_schema=False,
        production_files_touched=2,
        estimated_minutes=30,
    )


def test_render_codex_stdio_config_points_to_server() -> None:
    workspace = make_temp_dir("codex_test_ws_stdio_")
    try:
        cfg = render_codex_stdio_config(workspace)
        assert cfg["command"] == "python"
        assert str(workspace / "tools" / "shared_memory_mcp" / "serve.py") in cfg["args"][0]
        assert cfg["env"]["AI_SOLO_ROOT"] == str(workspace)
    finally:
        shutil.rmtree(workspace, ignore_errors=True)


def test_bootstrap_workspace_rewrites_placeholders() -> None:
    workspace = create_workspace(make_temp_dir("codex_test_ws_bootstrap_"))
    try:
        (workspace / ".codex").mkdir(parents=True, exist_ok=True)
        (workspace / ".codex" / "mcp.json").write_text(
            json.dumps({"mcpServers": {"other-server": {"command": "other"}}}),
            encoding="utf-8",
        )

        bootstrap_workspace(workspace, create_venv=False, install_dev=False)

        ai_context = (workspace / "AI_CONTEXT.md").read_text(encoding="utf-8")
        handoff_files = sorted(workspace.glob("COLDSTART_HANDOFF_*.md"))
        status = json.loads((workspace / ".ai-solo" / "status.json").read_text(encoding="utf-8"))
        plan = (workspace / ".ai-solo" / "plan.md").read_text(encoding="utf-8")
        current_action = (workspace / ".ai-solo" / "current_action.md").read_text(encoding="utf-8")
        codex_mcp = json.loads((workspace / ".codex" / "mcp.json").read_text(encoding="utf-8"))

        assert "REPLACE_WITH_PROJECT_ROOT" not in ai_context
        assert str(workspace) in ai_context
        assert len(handoff_files) == 1
        assert str(workspace) in handoff_files[0].read_text(encoding="utf-8")
        assert "Bootstrap complete." in status["summary"]
        assert status["execution_gate"] == "plan_then_execute_same_assistant"
        assert "risk_level: standard" in plan
        assert "Policy: `plan_then_execute_same_assistant`" in plan
        assert "Read the request, choose `trivial`, `standard`, or `formal`" in current_action
        assert codex_mcp["mcpServers"]["ai-solo-memory"]["command"] == "python"
        assert codex_mcp["mcpServers"]["other-server"]["command"] == "other"
    finally:
        shutil.rmtree(workspace, ignore_errors=True)


def test_bootstrap_preserves_real_plan_by_default() -> None:
    workspace = create_workspace(make_temp_dir("codex_test_ws_preserve_"))
    try:
        (workspace / ".ai-solo" / "plan.md").write_text(
            "# Working Plan\n\n## Scope\n\n- Requested outcome: keep me\n",
            encoding="utf-8",
        )

        bootstrap_workspace(workspace, create_venv=False, install_dev=False)

        plan = (workspace / ".ai-solo" / "plan.md").read_text(encoding="utf-8")
        assert "keep me" in plan
        assert "risk_level: standard" not in plan
    finally:
        shutil.rmtree(workspace, ignore_errors=True)


def test_detect_python_bin_prefers_workspace_venv() -> None:
    workspace = make_temp_dir("codex_test_ws_detect_")
    try:
        python_bin = workspace / ".venv" / "Scripts" / "python.exe"
        python_bin.parent.mkdir(parents=True, exist_ok=True)
        python_bin.write_text("", encoding="utf-8")
        assert detect_python_bin(workspace) == python_bin
    finally:
        shutil.rmtree(workspace, ignore_errors=True)


def test_render_codex_mcp_config_uses_detected_python() -> None:
    workspace = make_temp_dir("codex_test_ws_mcp_")
    try:
        python_bin = workspace / ".venv" / "Scripts" / "python.exe"
        python_bin.parent.mkdir(parents=True, exist_ok=True)
        python_bin.write_text("", encoding="utf-8")

        cfg = render_codex_mcp_config(workspace)

        assert cfg["mcpServers"]["ai-solo-memory"]["command"] == str(python_bin)
    finally:
        shutil.rmtree(workspace, ignore_errors=True)
