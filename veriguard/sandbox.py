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
