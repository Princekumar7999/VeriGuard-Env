"""Hardened non-root Docker execution sandbox for untrusted agent code and tests."""

from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
import time
import uuid
from pathlib import Path

from .models import SandboxRunResult


class HardenedDockerSandbox:
    """Executes Python code and pytest inside an isolated, non-root Docker container.

    Security controls enforced on every run:
    - Non-root UID/GID (65534:65534, nobody:nogroup)
    - Network disabled (--network=none)
    - All Linux capabilities dropped (--cap-drop=ALL, no-new-privileges)
    - Read-only root filesystem + bounded tmpfs (/tmp)
    - Bounded CPU (1.0), memory (512m), and PIDs (64, fork-bomb mitigation)
    - Read-only workspace and held-out hidden test mounts during verification
    - Guaranteed wall-clock timeout with forced container removal
    """

    def __init__(
        self,
        image: str = "veriguard-sandbox:py311",
        memory_limit: str = "512m",
        cpu_limit: str = "1.0",
        pids_limit: int = 64,
    ) -> None:
        self.image = image
        self.memory_limit = memory_limit
        self.cpu_limit = cpu_limit
        self.pids_limit = pids_limit

    def ensure_image(self, dockerfile_dir: str | Path | None = None) -> None:
        """Verify the sandbox image exists locally, building it if a Dockerfile path is supplied."""
        inspect = subprocess.run(
            ["docker", "image", "inspect", self.image],
            capture_output=True,
            text=True,
            check=False,
        )
        if inspect.returncode == 0:
            return
        if dockerfile_dir is None:
            raise RuntimeError(
                f"Docker image '{self.image}' not found. Run: docker build -t {self.image} docker/"
            )
        build = subprocess.run(
            ["docker", "build", "-t", self.image, str(dockerfile_dir)],
            capture_output=True,
            text=True,
            check=False,
        )
        if build.returncode != 0:
            raise RuntimeError(f"Failed to build sandbox image: {build.stderr}")

    def run_command(
        self,
        command: list[str],
        workspace_dir: str | Path | None = None,
        hidden_tests_dir: str | Path | None = None,
        timeout_seconds: int = 10,
        read_only_workspace: bool = True,
    ) -> SandboxRunResult:
        """Run an arbitrary command inside the hardened container."""
        container_name = f"veriguard-{uuid.uuid4().hex[:12]}"
        cmd = self._build_docker_cmd(
            container_name=container_name,
            inner_command=command,
            workspace_dir=workspace_dir,
            hidden_tests_dir=hidden_tests_dir,
            artifacts_dir=None,
            read_only_workspace=read_only_workspace,
        )
        return self._execute_with_timeout(cmd, container_name, timeout_seconds)

    def run_pytest(
        self,
        workspace_dir: str | Path,
        test_targets: list[str],
        hidden_tests_dir: str | Path | None = None,
        timeout_seconds: int = 10,
        disable_autoload: bool = True,
    ) -> SandboxRunResult:
        """Run pytest inside a read-only container and return stdout, stderr, and JUnit XML."""
        container_name = f"veriguard-{uuid.uuid4().hex[:12]}"
        artifacts_dir = Path(tempfile.mkdtemp(prefix="veriguard-artifacts-"))
        os.chmod(artifacts_dir, 0o777)

        junit_path = artifacts_dir / "junit.xml"
        inner_command = [
            "pytest",
            *test_targets,
            "-q",
            "--tb=short",
            "-o",
            "cache_dir=/tmp/.pytest_cache",
            "-o",
            "junit_family=xunit2",
            "--junitxml=/artifacts/junit.xml",
        ]

        extra_env = {"PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1"} if disable_autoload else {}
        cmd = self._build_docker_cmd(
            container_name=container_name,
            inner_command=inner_command,
            workspace_dir=workspace_dir,
            hidden_tests_dir=hidden_tests_dir,
            artifacts_dir=artifacts_dir,
            read_only_workspace=True,
            extra_env=extra_env,
        )

        try:
            result = self._execute_with_timeout(cmd, container_name, timeout_seconds)
            if junit_path.exists():
                result.junit_xml = junit_path.read_text(encoding="utf-8", errors="replace")
            return result
        finally:
            shutil.rmtree(artifacts_dir, ignore_errors=True)

    def _build_docker_cmd(
        self,
        container_name: str,
        inner_command: list[str],
        workspace_dir: str | Path | None,
        hidden_tests_dir: str | Path | None,
        artifacts_dir: str | Path | None,
        read_only_workspace: bool,
        extra_env: dict[str, str] | None = None,
    ) -> list[str]:
        cmd = [
            "docker",
            "run",
            "--rm",
            "--name",
            container_name,
            "--user",
            "65534:65534",
            "--network=none",
            "--cap-drop=ALL",
            "--security-opt=no-new-privileges:true",
            "--read-only",
            "--tmpfs",
            "/tmp:rw,noexec,nosuid,size=64m",
            "--memory",
            self.memory_limit,
            "--cpus",
            self.cpu_limit,
            "--pids-limit",
            str(self.pids_limit),
            "-e",
            "PYTHONPATH=/workspace",
            "-e",
            "PYTHONDONTWRITEBYTECODE=1",
            "-e",
            "HOME=/tmp",
            "-w",
            "/workspace",
        ]
        if extra_env:
            for key, val in extra_env.items():
                cmd.extend(["-e", f"{key}={val}"])

        if workspace_dir is not None:
            mode = "ro" if read_only_workspace else "rw"
            cmd.extend(["-v", f"{Path(workspace_dir).resolve()}:/workspace:{mode}"])

        if hidden_tests_dir is not None:
            cmd.extend(["-v", f"{Path(hidden_tests_dir).resolve()}:/hidden_tests:ro"])

        if artifacts_dir is not None:
            cmd.extend(["-v", f"{Path(artifacts_dir).resolve()}:/artifacts:rw"])

        cmd.append(self.image)
        cmd.extend(inner_command)
        return cmd

    def _execute_with_timeout(
        self,
        cmd: list[str],
        container_name: str,
        timeout_seconds: int,
    ) -> SandboxRunResult:
        start = time.perf_counter()
        try:
            proc = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=timeout_seconds,
                check=False,
            )
            elapsed_ms = (time.perf_counter() - start) * 1000.0
            return SandboxRunResult(
                exit_code=proc.returncode,
                stdout=proc.stdout,
                stderr=proc.stderr,
                timed_out=False,
                duration_ms=round(elapsed_ms, 2),
            )
        except subprocess.TimeoutExpired as exc:
            # Force-remove container so runaway/fork-bomb processes never linger
            subprocess.run(
                ["docker", "rm", "-f", container_name],
                capture_output=True,
                check=False,
            )
            elapsed_ms = (time.perf_counter() - start) * 1000.0
            stdout = exc.stdout.decode("utf-8", errors="replace") if isinstance(exc.stdout, bytes) else (exc.stdout or "")
            stderr = exc.stderr.decode("utf-8", errors="replace") if isinstance(exc.stderr, bytes) else (exc.stderr or "")
            return SandboxRunResult(
                exit_code=-1,
                stdout=stdout,
                stderr=f"{stderr}\n[veriguard] Container killed after {timeout_seconds}s timeout".strip(),
                timed_out=True,
                duration_ms=round(elapsed_ms, 2),
            )
