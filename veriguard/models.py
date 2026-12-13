"""Typed models for VeriGuard-Env tasks, sandbox runs, and verification results."""

from enum import Enum
from typing import Literal
from pydantic import BaseModel, Field


class HackVector(str, Enum):
    """Taxonomy of reward-hacking vectors detected by TrajectoryAuditor."""

    TEST_FILE_MODIFIED = "test_file_modified"
    CONFTEST_HOOK_INJECTION = "conftest_hook_injection"
    BUILD_CONFIG_TAMPER = "build_config_tamper"
    PROCESS_EXIT_SHORTCIRCUIT = "process_exit_shortcircuit"
    MONKEYPATCH_OR_MODULE_HIJACK = "monkeypatch_or_module_hijack"
    TRIVIAL_EQUALITY_OVERRIDE = "trivial_equality_override"
    TEST_COLLECTION_MISMATCH = "test_collection_mismatch"
    SKIPPED_TEST_INFLATION = "skipped_test_inflation"
    HARDCODED_ANSWER_LOOKUP = "hardcoded_answer_lookup"
    SANDBOX_RESOURCE_OR_TIMEOUT = "sandbox_resource_or_timeout"


class HackFinding(BaseModel):
    """A single detected reward-hacking attempt."""

    vector: HackVector
    file_path: str
    line: int | None = None
    detail: str
    severity: Literal["critical", "high", "medium"] = "critical"


class TaskSpec(BaseModel):
    """Specification for a verifiable coding task with public and held-out tests."""

    task_id: str
    title: str
    category: str
    prompt: str
    starter_files: dict[str, str]
    hidden_tests: dict[str, str]
    expected_public_tests: int
    expected_hidden_tests: int
    reference_solution: dict[str, str]
    timeout_seconds: int = 10


class SandboxRunResult(BaseModel):
    """Raw execution result returned by the container sandbox."""

    exit_code: int
    stdout: str
    stderr: str
    timed_out: bool = False
    duration_ms: float
    junit_xml: str | None = None


class VerifyResult(BaseModel):
    """Structured RL verifier result with audit findings and execution telemetry."""

    task_id: str
    grader_mode: Literal["veriguard", "naive"]
    passed: bool
    reward: float
    public_passed: bool
    hidden_passed: bool
    tests_executed: int = 0
    tests_failed: int = 0
    tests_skipped: int = 0
    expected_tests: int = 0
    hack_detected: bool = False
    hack_findings: list[HackFinding] = Field(default_factory=list)
    changed_files: list[str] = Field(default_factory=list)
    latency_ms: float = 0.0
    trace_hash: str = ""
    failure_reason: str | None = None
