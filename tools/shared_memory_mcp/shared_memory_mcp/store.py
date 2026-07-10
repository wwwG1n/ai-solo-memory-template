from __future__ import annotations

import json
import os
import threading
import time
import uuid
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from .models import EventRecord, WorkflowStatus


class SharedMemoryStore:
    """File-backed state with atomic replacements and a workspace-wide writer lock."""

    STALE_LOCK_SECONDS = 60.0

    def __init__(self, root: str | Path) -> None:
        self.root = Path(root).resolve()
        self.ai_solo_dir = self.root / ".ai-solo"
        self.ai_context_path = self.root / "AI_CONTEXT.md"
        self.status_path = self.ai_solo_dir / "status.json"
        self.events_path = self.ai_solo_dir / "events.jsonl"
        self.plan_path = self.ai_solo_dir / "plan.md"
        self.task_board_path = self.ai_solo_dir / "task_board.md"
        self.current_action_path = self.ai_solo_dir / "current_action.md"
        self.review_findings_path = self.ai_solo_dir / "review_findings.md"
        self.review_history_path = self.ai_solo_dir / "review_history.jsonl"
        self.review_state_path = self.ai_solo_dir / "review_state.json"
        self.blockers_path = self.ai_solo_dir / "blockers.md"
        self.lock_path = self.ai_solo_dir / ".workflow.lock"
        self._lock = threading.RLock()

    def ensure_layout(self) -> None:
        self.ai_solo_dir.mkdir(parents=True, exist_ok=True)
        defaults: dict[Path, str] = {
            self.ai_context_path: "# AI Context Journal\n",
            self.plan_path: "# Working Plan\n",
            self.task_board_path: "# Task Board\n",
            self.current_action_path: "# Current Action\n",
            self.review_findings_path: "# Review Findings\n",
            self.review_history_path: "",
            self.review_state_path: json.dumps(self.empty_review_state(), indent=2) + "\n",
            self.blockers_path: "# Blockers\n",
            self.events_path: "",
        }
        for path, content in defaults.items():
            if not path.exists():
                path.write_text(content, encoding="utf-8")

    @staticmethod
    def empty_review_state() -> dict[str, object]:
        return {
            "schema_version": 1,
            "last_review_id": None,
            "reviewed_revision": None,
            "evidence": [],
            "findings": [],
        }

    @contextmanager
    def mutation_lock(self, timeout_seconds: float = 10.0) -> Iterator[None]:
        """Serialize read-modify-write transactions across local MCP processes."""
        with self._lock:
            deadline = time.monotonic() + timeout_seconds
            while True:
                try:
                    fd = os.open(self.lock_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                except FileExistsError:
                    self._reclaim_dead_lock()
                    if time.monotonic() >= deadline:
                        raise TimeoutError(f"Timed out waiting for workflow lock: {self.lock_path}")
                    time.sleep(0.05)
                    continue
                try:
                    os.write(fd, f"pid={os.getpid()}\ncreated_at={time.time()}\n".encode("utf-8"))
                    break
                finally:
                    os.close(fd)
            try:
                yield
            finally:
                try:
                    self.lock_path.unlink()
                except FileNotFoundError:
                    pass

    def _reclaim_dead_lock(self) -> None:
        """Remove only an old lock whose recorded owner process no longer exists."""
        try:
            lock_stat = self.lock_path.stat()
        except FileNotFoundError:
            return
        if time.time() - lock_stat.st_mtime < self.STALE_LOCK_SECONDS:
            return
        try:
            lines = self.lock_path.read_text(encoding="utf-8").splitlines()
            pid_line = next(line for line in lines if line.startswith("pid="))
            pid = int(pid_line.split("=", 1)[1])
        except (OSError, StopIteration, ValueError):
            return
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            try:
                if self.lock_path.stat().st_ino == lock_stat.st_ino:
                    self.lock_path.unlink()
            except FileNotFoundError:
                pass
        except PermissionError:
            return

    def _read_text(self, path: Path) -> str:
        if not path.exists():
            return ""
        return path.read_text(encoding="utf-8")

    def _write_text(self, path: Path, content: str) -> None:
        with self._lock:
            self._atomic_write_text(path, content)

    def _atomic_write_text(self, path: Path, content: str) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        temp_path = path.with_name(f".{path.name}.{uuid.uuid4().hex}.tmp")
        temp_path.write_text(content, encoding="utf-8")
        temp_path.replace(path)

    def read_status(self) -> WorkflowStatus:
        payload = json.loads(self.status_path.read_text(encoding="utf-8"))
        payload.setdefault("revision", 0)
        return WorkflowStatus(**payload)

    def write_status(self, status: WorkflowStatus) -> None:
        self._write_text(self.status_path, json.dumps(status.to_dict(), ensure_ascii=False, indent=2) + "\n")

    def append_event(self, event: EventRecord) -> None:
        with self._lock:
            with self.events_path.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(event.to_dict(), ensure_ascii=False) + "\n")
                handle.flush()
                os.fsync(handle.fileno())

    def iter_events(self) -> list[EventRecord]:
        if not self.events_path.exists():
            return []
        events: list[EventRecord] = []
        for raw_line in self.events_path.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if line:
                events.append(EventRecord(**json.loads(line)))
        return events

    def read_review_state(self) -> dict[str, object]:
        if not self.review_state_path.exists():
            return self.empty_review_state()
        return json.loads(self.review_state_path.read_text(encoding="utf-8"))

    def write_review_state(self, state: dict[str, object]) -> None:
        self._write_text(self.review_state_path, json.dumps(state, ensure_ascii=False, indent=2) + "\n")

    def append_review_cycle(self, cycle: dict[str, object]) -> None:
        with self._lock:
            with self.review_history_path.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(cycle, ensure_ascii=False) + "\n")
                handle.flush()
                os.fsync(handle.fileno())

    def read_ai_context(self) -> str:
        return self._read_text(self.ai_context_path)

    def read_task_board(self) -> str:
        return self._read_text(self.task_board_path)

    def read_plan(self) -> str:
        return self._read_text(self.plan_path)

    def write_plan(self, content: str) -> None:
        self._write_text(self.plan_path, content)

    def read_current_action(self) -> str:
        return self._read_text(self.current_action_path)

    def write_current_action(self, content: str) -> None:
        self._write_text(self.current_action_path, content)

    def read_review_findings(self) -> str:
        return self._read_text(self.review_findings_path)

    def write_review_findings(self, content: str) -> None:
        self._write_text(self.review_findings_path, content)

    def read_blockers(self) -> str:
        return self._read_text(self.blockers_path)
