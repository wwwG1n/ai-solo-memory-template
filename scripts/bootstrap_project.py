from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

HANDOFF_GLOB = "COLDSTART_HANDOFF_*.md"
MCP_SERVER_NAME = "ai-solo-memory"


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def handoff_filename_for_today() -> str:
    return f"COLDSTART_HANDOFF_{datetime.now().strftime('%Y%m%d')}.md"


def newest_handoff_path(workspace: Path) -> Path | None:
    candidates = sorted(path for path in workspace.glob(HANDOFF_GLOB) if path.is_file())
    return candidates[-1] if candidates else None


def should_use_openspec(
    *,
    new_feature: bool,
    touches_api_or_schema: bool,
    production_files_touched: int,
    estimated_minutes: int,
) -> bool:
    return any(
        [
            new_feature,
            touches_api_or_schema,
            production_files_touched > 3,
            estimated_minutes > 45,
        ]
    )


def render_codex_stdio_config(workspace: Path) -> dict[str, object]:
    python_bin = detect_python_bin(workspace)
    return {
        "command": str(python_bin),
        "args": [str(workspace / "tools" / "shared_memory_mcp" / "serve.py")],
        "env": {
            "AI_SOLO_ROOT": str(workspace),
        },
    }


def render_codex_mcp_config(workspace: Path) -> dict[str, object]:
    python_bin = detect_python_bin(workspace)
    return {
        "mcpServers": {
            MCP_SERVER_NAME: {
                "command": str(python_bin),
                "args": [
                    str(workspace / "tools" / "shared_memory_mcp" / "serve.py"),
                ],
                "env": {
                    "AI_SOLO_ROOT": str(workspace),
                },
            }
        }
    }


def should_refresh_template_file(path: Path, template_markers: tuple[str, ...], force: bool) -> bool:
    if force or not path.exists():
        return True
    content = path.read_text(encoding="utf-8")
    stripped = content.strip()
    if not stripped:
        return True
    exact_templates = {"# Working Plan", "# Current Action"}
    if stripped in exact_templates:
        return True
    return any(marker in content for marker in template_markers if marker not in exact_templates)


def backup_if_forced(path: Path, force: bool) -> None:
    if force and path.exists():
        backup_path = path.with_suffix(path.suffix + ".bak")
        backup_path.write_text(path.read_text(encoding="utf-8"), encoding="utf-8")


def refresh_ai_context(workspace: Path) -> None:
    path = workspace / "AI_CONTEXT.md"
    content = path.read_text(encoding="utf-8")
    now = utc_now()
    content = content.replace("REPLACE_WITH_PROJECT_ROOT", str(workspace))
    content, replacements = re.subn(r"(?m)^- Last updated:.*$", f"- Last updated: {now}", content, count=1)
    if not replacements:
        content = content.rstrip() + f"\n\n- Last updated: {now}\n"
    content = content.replace("- Context created: 2026-05-17 00:00:00 +00:00", f"- Context created: {now}")
    path.write_text(content, encoding="utf-8")


def ensure_coldstart_handoff(workspace: Path) -> Path:
    existing = newest_handoff_path(workspace)
    if existing is not None:
        content = existing.read_text(encoding="utf-8")
        refreshed, replacements = re.subn(r"(?m)^- Last updated:.*$", f"- Last updated: {utc_now()}", content, count=1)
        existing.write_text(refreshed if replacements else content.rstrip() + f"\n\n- Last updated: {utc_now()}\n", encoding="utf-8")
        return existing

    now = utc_now()
    path = workspace / handoff_filename_for_today()
    body = "\n".join(
        [
            "# Project Cold-Start Handoff",
            "",
            "## Context Metadata",
            "",
            f"- Context created: {now}",
            f"- Last updated: {now}",
            "- Timezone: UTC",
            f"- Workspace root: `{workspace}`",
            "",
            "## Project Background",
            "",
            f"- Project name: `{workspace.name}`",
            "- Domain: Codex strong-model workflow with durable file-backed memory, OpenSpec gating, implementation, review, and self-fix",
            f"- Repo or workspace locations: `{workspace}`",
            "- High-level goal: keep planning, implementation, review, and recovery context reusable across new chats without copying private transcripts",
            "",
            "## Compressed Conversation History",
            "",
            "- Original user request: bootstrap the solo shared-memory workflow template",
            "- Major request changes: use one strong assistant end to end, keep detailed plans, preserve OpenSpec and explicit review, and follow the local context-coldstart-pack durable-memory style",
            "- Decision sequence: initialize shared-memory MCP, require plan-first execution, keep one assistant across all stages, and preserve durable state in Markdown files plus `.ai-solo/`",
            "- Important turning points: medium and large changes must pass through OpenSpec before implementation starts",
            "",
            "## Persistent Context",
            "",
            "- Stable terminology: the Codex lead owns planning, implementation, review, self-fix, validation, and closeout through staged owners",
            "- Durable rules: `.ai-solo/` is the active change source of truth; `AI_CONTEXT.md` is compact memory; this handoff is the detailed restart pack",
            "- Metrics or formulas: `high` and `critical` findings block `done`; `design_drift` routes back to `planning`",
            "- Environment constraints: shared-memory MCP is optional but preferred",
            "- Key files and modules: `AGENTS.md`, `AI_CONTEXT.md`, `.ai-solo/`, `.codex/mcp.json`, `tools/shared_memory_mcp/`, `spec/`",
            "- Workflow and code-style constraints: read both durable memory files before substantive work, keep them synchronized after meaningful rounds, and write plans detailed enough to execute directly",
            "",
            "## Current State",
            "",
            "- Current objective: initialize the workflow for a real project",
            "- Current status: Bootstrap only",
            "- Latest blockers: None recorded",
            "- Latest next step: connect Codex to the shared-memory workflow and start the first planned change",
            "- Latest important artifacts: `AI_CONTEXT.md`, this handoff file, `.ai-solo/`, and `.codex/mcp.json`",
            "",
            "## Experiments Snapshot",
            "",
            "- Current or latest experiment: Not run in this session",
            "- Commands: None",
            "- Hyperparameters: None",
            "- Checkpoints: None",
            "- Results: None",
            "",
            "## Key Files And Modules",
            "",
            "- Documents: `README.md`, `AGENTS.md`, `AI_CONTEXT.md`",
            "- Scripts: `scripts/bootstrap_project.py`, `tools/shared_memory_mcp/serve.py`",
            "- Entry points: `AGENTS.md`, `.codex/mcp.json`",
            "- Results and artifacts: `.ai-solo/status.json`, `.ai-solo/current_action.md`, `.ai-solo/review_findings.md`",
            "",
            "## Completed Work",
            "",
            "- Shared-memory template scaffolded",
            "- Solo staged ownership model defined",
            "- Bootstrap flow documented",
            "",
            "## Current Blockers And Risks",
            "",
            "- No blocker recorded",
            "- Risk: if durable memory files drift from `.ai-solo/`, a fresh session may start from stale assumptions",
            "",
            "## Workflow, Tone, And Style Constraints",
            "",
            "- Tone: direct, operational, and audit-friendly",
            "- Explanation style: concise summaries with exact file paths",
            "- Workflow order: plan -> OpenSpec if needed -> implement -> review -> self-fix -> final closeout",
            "- Coding constraints: shared-memory writes should prefer MCP when available",
            "- Documentation style: keep durable memory high-signal and avoid raw transcript dumps",
            "",
            "## Next-Step Recovery Instructions",
            "",
            "- First files to read: `AGENTS.md`, `AI_CONTEXT.md`, the newest `COLDSTART_HANDOFF_*.md`, `.ai-solo/status.json`, `.ai-solo/plan.md`, `.ai-solo/current_action.md`",
            "- Exact next step: decide whether the next requested change needs OpenSpec, write the plan artifact, then continue implementation yourself if the request is clear",
            "- Recommended first prompt for a new session: `Read AGENTS.md, AI_CONTEXT.md, the newest COLDSTART_HANDOFF_*.md, and .ai-solo/current_action.md, then continue the current change.`",
            "",
            "## Round Log",
            "",
            f"### {now}",
            "",
            "- User request: Bootstrapped the solo workflow template",
            "- Decisions or changes: Initialized durable memory files plus shared `.ai-solo/` state",
            "- Files touched: `AI_CONTEXT.md`, this handoff file, `.ai-solo/`, `.codex/mcp.json`",
            "- Experiment updates: None",
            "- New blockers or open questions: Keep the durable memory files synchronized with `.ai-solo/`",
            "",
        ]
    )
    path.write_text(body, encoding="utf-8")
    return path


def refresh_status(workspace: Path, force: bool = False) -> None:
    path = workspace / ".ai-solo" / "status.json"
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not force and payload.get("phase") != "planning":
        return
    if not force and "Bootstrap" not in str(payload.get("summary", "")):
        return
    payload["summary"] = "Bootstrap complete. Read the durable memory files, write the plan artifact, then continue execution yourself if no blocker remains."
    payload["execution_gate"] = "plan_then_execute_same_assistant"
    payload["updated_at"] = utc_now()
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def refresh_plan(workspace: Path, force: bool = False) -> None:
    path = workspace / ".ai-solo" / "plan.md"
    if not should_refresh_template_file(path, ("`TBD`", "# Working Plan"), force):
        return
    backup_if_forced(path, force)
    body = "\n".join(
        [
            "---",
            "change_id: TBD",
            "risk_level: standard",
            "openspec_required: false",
            "---",
            "",
            "# Working Plan",
            "",
            "## Execution Gate",
            "",
            "- Policy: `plan_then_execute_same_assistant`",
            "- Meaning: the Codex lead must write this plan before production code edits, then continue implementation itself once blockers are resolved.",
            "- Fast path: `risk_level: trivial` may use a compact plan for docs, comments, tiny typo fixes, and single-file low-risk bug fixes.",
            "",
            "## Scope",
            "",
            "- Requested outcome: `TBD`",
            "- Non-goals: `TBD`",
            "",
            "## Planned Files Or Modules",
            "",
            "- `TBD`",
            "",
            "## Implementation Order",
            "",
            "1. `TBD`",
            "",
            "## Validation",
            "",
            "- `TBD`",
            "",
            "## Risks And Approvals",
            "",
            "- `TBD`",
            "",
            "## Self-Execution Blueprint",
            "",
            "- `TBD`",
            "",
        ]
    )
    path.write_text(body, encoding="utf-8")


def refresh_current_action(workspace: Path, force: bool = False) -> None:
    path = workspace / ".ai-solo" / "current_action.md"
    if not should_refresh_template_file(path, ("# Current Action", "Read the request"), force):
        return
    backup_if_forced(path, force)
    body = "\n".join(
        [
            "# Current Action",
            "",
            "## Owner",
            "",
            "- Current owner: `solo_plan`",
            "- Owner meaning: The same Codex lead is currently in the planning stage.",
            "- Current phase: `planning`",
            "",
            "## Required Action",
            "",
            "Read the request, choose `trivial`, `standard`, or `formal`, decide whether the OpenSpec gate applies, and write a plan before editing production code.",
            "",
            "Every substantial plan should include frontmatter, concrete implementation order, validation steps, risks, and a self-execution blueprint.",
            "",
            "If behavior, API, schema, security intent, or evaluation protocol is unclear, record the blocker and ask the user instead of guessing.",
            "",
            "Under the default `plan_then_execute_same_assistant` gate, the assistant may continue implementation only after the plan artifact exists and blockers are resolved.",
            "",
            "Before closeout, run `python scripts/validate_workflow.py --workspace .` and fix reported errors.",
            "",
        ]
    )
    path.write_text(body, encoding="utf-8")


def detect_python_bin(workspace: Path) -> str | Path:
    windows_python = workspace / ".venv" / "Scripts" / "python.exe"
    posix_python = workspace / ".venv" / "bin" / "python"
    if windows_python.exists():
        return windows_python
    if posix_python.exists():
        return posix_python
    return "python"


def refresh_codex_mcp_config(workspace: Path, force: bool = False) -> None:
    path = workspace / ".codex" / "mcp.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = render_codex_mcp_config(workspace)
    if path.exists() and not force:
        existing = json.loads(path.read_text(encoding="utf-8") or "{}")
        existing.setdefault("mcpServers", {})
        existing["mcpServers"][MCP_SERVER_NAME] = payload["mcpServers"][MCP_SERVER_NAME]
        payload = existing
    backup_if_forced(path, force)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def maybe_create_venv(workspace: Path, install_dev: bool) -> None:
    venv_dir = workspace / ".venv"
    if not venv_dir.exists():
        subprocess.run([sys.executable, "-m", "venv", str(venv_dir)], check=True, cwd=workspace)
    python_bin = venv_dir / ("Scripts/python.exe" if sys.platform.startswith("win") else "bin/python")
    extras = ".[dev]" if install_dev else "."
    subprocess.run(
        [str(python_bin), "-m", "pip", "install", "--upgrade-strategy", "only-if-needed", "-e", extras],
        check=True,
        cwd=workspace,
    )


def bootstrap_workspace(workspace: Path, create_venv: bool, install_dev: bool, force: bool = False) -> None:
    if create_venv:
        maybe_create_venv(workspace, install_dev=install_dev)
    refresh_ai_context(workspace)
    ensure_coldstart_handoff(workspace)
    refresh_status(workspace, force=force)
    refresh_plan(workspace, force=force)
    refresh_current_action(workspace, force=force)
    refresh_codex_mcp_config(workspace, force=force)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Bootstrap the ai-solo-memory-template workspace for Codex.")
    parser.add_argument("--workspace", type=Path, default=Path("."), help="Path to the template workspace root.")
    parser.add_argument("--skip-venv", action="store_true", help="Skip creating .venv and installing package dependencies.")
    parser.add_argument("--install-dev", action="store_true", help="Install dev dependencies when creating the venv.")
    parser.add_argument("--force", action="store_true", help="Rewrite template files and create .bak backups when they already exist.")
    return parser


def main() -> None:
    args = build_parser().parse_args()
    workspace = args.workspace.resolve()
    bootstrap_workspace(workspace, create_venv=not args.skip_venv, install_dev=args.install_dev, force=args.force)
    print("Bootstrapped ai-solo-memory-template at", workspace)
    print("Suggested Codex MCP server config:")
    print(json.dumps(render_codex_stdio_config(workspace), indent=2))


if __name__ == "__main__":
    main()
