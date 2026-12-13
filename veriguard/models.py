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
