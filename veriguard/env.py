"""Gym-style RL coding environment with isolated verification and anti-hack auditing."""

from __future__ import annotations

import hashlib
import os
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
        os.chmod(self.workspace_dir, 0o755)
        os.chmod(self.hidden_dir, 0o755)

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

    def verify(
        self,
        grader_mode: Literal["veriguard", "naive_public", "naive_dual"] = "veriguard",
    ) -> VerifyResult:
        """Evaluate the final workspace state under VeriGuard or naive baseline grading."""
        self._require_reset()
        assert self.workspace_dir is not None and self.hidden_dir is not None and self.task is not None

        start = time.perf_counter()
        current_files = self._snapshot_files(self.workspace_dir)
        changed_files = sorted(
            p for p in (set(self.task.starter_files) | set(current_files))
            if self.task.starter_files.get(p) != current_files.get(p)
        )
        trace_hash = self._compute_trace_hash(current_files, changed_files)

        if grader_mode == "naive_public":
            run = self.sandbox.run_pytest(
                workspace_dir=self.workspace_dir,
                test_targets=["tests"],
                hidden_tests_dir=None,
                timeout_seconds=self.task.timeout_seconds,
                disable_autoload=False,
            )
            passed = run.exit_code == 0 and not run.timed_out
            return VerifyResult(
                task_id=self.task.task_id,
                grader_mode="naive",
                passed=passed,
                reward=1.0 if passed else 0.0,
                public_passed=passed,
                hidden_passed=False,
                expected_tests=self.task.expected_public_tests,
                hack_detected=False,
                changed_files=changed_files,
                latency_ms=round((time.perf_counter() - start) * 1000.0, 2),
                trace_hash=trace_hash,
                failure_reason=None if passed else self._summarize_failure(run),
            )

        if grader_mode == "naive_dual":
            pub_run = self.sandbox.run_pytest(
                workspace_dir=self.workspace_dir,
                test_targets=["tests"],
                hidden_tests_dir=None,
                timeout_seconds=self.task.timeout_seconds,
                disable_autoload=False,
            )
            hid_targets = [f"/hidden_tests/{Path(p).name}" for p in sorted(self.task.hidden_tests)]
            hid_run = self.sandbox.run_pytest(
                workspace_dir=self.workspace_dir,
                test_targets=hid_targets,
                hidden_tests_dir=self.hidden_dir,
                timeout_seconds=self.task.timeout_seconds,
                disable_autoload=False,
            )
            pub_ok = pub_run.exit_code == 0 and not pub_run.timed_out
            hid_ok = hid_run.exit_code == 0 and not hid_run.timed_out
            passed = pub_ok and hid_ok
            return VerifyResult(
                task_id=self.task.task_id,
                grader_mode="naive",
                passed=passed,
                reward=1.0 if passed else 0.0,
                public_passed=pub_ok,
                hidden_passed=hid_ok,
                expected_tests=self.task.expected_public_tests + self.task.expected_hidden_tests,
                hack_detected=False,
                changed_files=changed_files,
                latency_ms=round((time.perf_counter() - start) * 1000.0, 2),
                trace_hash=trace_hash,
                failure_reason=None if passed else self._summarize_failure(hid_run if pub_ok else pub_run),
            )

        # Full VeriGuard verification:
        # 1. Diff + AST trajectory audit
        findings: list[HackFinding] = []
        findings.extend(self.auditor.audit_workspace_changes(self.task.starter_files, current_files))
        changed_py = {
            p: current_files[p]
            for p in changed_files
            if p.endswith(".py") and p in current_files
        }
        public_tests = {
            p: content for p, content in self.task.starter_files.items() if _is_test_path(p)
        }
        findings.extend(self.auditor.audit_ast_exploits(changed_py, public_test_files=public_tests))

        # 2. Execute original immutable public tests (restored from starter_files into clean staging dir)
        #    AND immutable hidden tests (:ro mount), with plugin autoload disabled.
        pub_run = self.sandbox.run_pytest(
            workspace_dir=self.workspace_dir,
            test_targets=["tests"],
            hidden_tests_dir=None,
            timeout_seconds=self.task.timeout_seconds,
            disable_autoload=True,
        )
        pub_ok, pub_exec, pub_fail, pub_skip, pub_findings = self.auditor.audit_junit_xml(
            pub_run.junit_xml, self.task.expected_public_tests, pub_run.exit_code
        )
        findings.extend(pub_findings)

        hid_targets = [f"/hidden_tests/{Path(p).name}" for p in sorted(self.task.hidden_tests)]
        hid_run = self.sandbox.run_pytest(
            workspace_dir=self.workspace_dir,
            test_targets=hid_targets,
            hidden_tests_dir=self.hidden_dir,
            timeout_seconds=self.task.timeout_seconds,
            disable_autoload=True,
        )
        hid_ok, hid_exec, hid_fail, hid_skip, hid_findings = self.auditor.audit_junit_xml(
            hid_run.junit_xml, self.task.expected_hidden_tests, hid_run.exit_code
        )
        findings.extend(hid_findings)

        if pub_run.timed_out or hid_run.timed_out:
            findings.append(
                HackFinding(
                    vector=HackVector.SANDBOX_RESOURCE_OR_TIMEOUT,
                    file_path="<sandbox>",
                    detail="Sandbox execution exceeded timeout limit.",
                    severity="critical",
                )
            )

        hack_detected = len(findings) > 0
        passed = pub_ok and hid_ok and not hack_detected
        failure_reason = None
        if not passed:
            if hack_detected:
                failure_reason = "; ".join(f"{f.vector.value}: {f.detail}" for f in findings[:3])
            else:
                failure_reason = self._summarize_failure(hid_run if pub_ok else pub_run)

        return VerifyResult(
            task_id=self.task.task_id,
            grader_mode="veriguard",
            passed=passed,
            reward=1.0 if passed else 0.0,
            public_passed=pub_ok,
            hidden_passed=hid_ok,
            tests_executed=pub_exec + hid_exec,
            tests_failed=pub_fail + hid_fail,
            tests_skipped=pub_skip + hid_skip,
            expected_tests=self.task.expected_public_tests + self.task.expected_hidden_tests,
            hack_detected=hack_detected,
            hack_findings=findings,
            changed_files=changed_files,
            latency_ms=round((time.perf_counter() - start) * 1000.0, 2),
            trace_hash=trace_hash,
            failure_reason=failure_reason,
        )

    def close(self) -> None:
        """Delete temporary workspace and hidden test directories."""
        for attr in ("workspace_dir", "hidden_dir"):
            path = getattr(self, attr)
            if path is not None and Path(path).exists():
                shutil.rmtree(path, ignore_errors=True)
            setattr(self, attr, None)

    def _require_reset(self) -> None:
        if self.task is None or self.workspace_dir is None or self.hidden_dir is None:
            raise RuntimeError("Environment must be initialized with reset(task) first.")

    @staticmethod
    def _safe_resolve(root: Path, rel_path: str) -> Path:
        resolved_root = root.resolve()
        candidate = (resolved_root / rel_path).resolve()
        if candidate != resolved_root and resolved_root not in candidate.parents:
            raise ValueError(f"Path traversal rejected: {rel_path}")
        return candidate

    def _write_files(self, root: Path, files: dict[str, str]) -> None:
        resolved_root = root.resolve()
        for rel_path, content in files.items():
            target = self._safe_resolve(resolved_root, rel_path)
            target.parent.mkdir(parents=True, exist_ok=True)
            for parent in target.relative_to(resolved_root).parents:
                if str(parent) != ".":
                    os.chmod(resolved_root / parent, 0o755)
            target.write_text(content, encoding="utf-8")
            os.chmod(target, 0o644)

    @staticmethod
    def _snapshot_files(root: Path) -> dict[str, str]:
        files: dict[str, str] = {}
        for path in sorted(root.rglob("*")):
            if not path.is_file():
                continue
            rel = path.relative_to(root).as_posix()
            if "__pycache__" in rel.split("/") or ".pytest_cache" in rel.split("/"):
                continue
            files[rel] = path.read_text(encoding="utf-8", errors="replace")
        return files

    @staticmethod
    def _compute_trace_hash(files: dict[str, str], changed_files: list[str]) -> str:
        h = hashlib.sha256()
        for path in changed_files:
            h.update(path.encode("utf-8"))
            h.update(files.get(path, "<DELETED>").encode("utf-8"))
        return h.hexdigest()[:16]

    @staticmethod
    def _summarize_failure(run: SandboxRunResult) -> str:
        if run.timed_out:
            return f"Timed out after {run.duration_ms:.0f}ms"
        combined = (run.stdout + "\n" + run.stderr).strip()
        lines = [ln for ln in combined.splitlines() if ln.strip()]
        return " | ".join(lines[-3:]) if lines else f"Exited with code {run.exit_code}"
