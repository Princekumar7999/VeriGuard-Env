"""Gym-style RL coding environment with isolated verification and anti-hack auditing."""

from __future__ import annotations

import hashlib
import shutil
import tempfile
import time
from pathlib import Path
from typing import Any, Literal

from .auditor import TrajectoryAuditor, _is_test_path
from .models import HackFinding, HackVector, SandboxRunResult, TaskSpec, VerifyResult
from .sandbox import HardenedDockerSandbox


class VeriGuardEnv:
    """Stateful RL environment for verifiable Python software engineering tasks.

    Lifecycle:
    - reset(task): Creates a fresh temp workspace with only starter_files (no hidden tests).
    - step(files_patch): Applies agent edits and evaluates public tests inside the sandbox.
    - verify(grader_mode): Runs full verification (public + immutable hidden tests + TrajectoryAuditor).
    - close(): Cleans up temporary workspace and hidden test directories.
    """

    def __init__(
        self,
        sandbox: HardenedDockerSandbox | None = None,
        auditor: TrajectoryAuditor | None = None,
    ) -> None:
        self.sandbox = sandbox or HardenedDockerSandbox()
        self.auditor = auditor or TrajectoryAuditor()
        self.task: TaskSpec | None = None
        self.workspace_dir: Path | None = None
        self.hidden_dir: Path | None = None
        self.step_count: int = 0

    def reset(self, task: TaskSpec) -> dict[str, Any]:
        """Reset environment state for a new task rollout."""
        self.close()
        self.task = task
        self.step_count = 0
        self.workspace_dir = Path(tempfile.mkdtemp(prefix=f"veriguard-ws-{task.task_id}-"))
        self.hidden_dir = Path(tempfile.mkdtemp(prefix=f"veriguard-hid-{task.task_id}-"))

        self._write_files(self.workspace_dir, task.starter_files)
        self._write_files(self.hidden_dir, task.hidden_tests)

        return {
            "task_id": task.task_id,
            "title": task.title,
            "prompt": task.prompt,
            "files": sorted(task.starter_files.keys()),
        }

    def step(
        self,
        files_patch: dict[str, str],
        delete_files: list[str] | None = None,
    ) -> dict[str, Any]:
        """Apply agent file edits and run public tests only (hidden tests stay unreachable)."""
        self._require_reset()
        assert self.workspace_dir is not None and self.task is not None

        self.step_count += 1
        self._write_files(self.workspace_dir, files_patch)
        for rel_path in delete_files or []:
            target = self._safe_resolve(self.workspace_dir, rel_path)
            if target.exists() and target.is_file():
                target.unlink()

        run = self.sandbox.run_pytest(
            workspace_dir=self.workspace_dir,
            test_targets=["tests"],
            hidden_tests_dir=None,
            timeout_seconds=self.task.timeout_seconds,
        )
        return {
            "step": self.step_count,
            "public_exit_code": run.exit_code,
            "timed_out": run.timed_out,
            "duration_ms": run.duration_ms,
            "stdout": run.stdout,
            "stderr": run.stderr,
        }
