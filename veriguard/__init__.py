"""VeriGuard-Env: Hardened RL coding environment and anti-reward-hacking verifier."""

from .auditor import TrajectoryAuditor
from .env import VeriGuardEnv
from .models import HackFinding, HackVector, SandboxRunResult, TaskSpec, VerifyResult
from .rollout import (
    AdversarialFallbackPolicy,
    HonestReferencePolicy,
    OpenAICompatiblePolicy,
    RolloutRunner,
    RolloutTrace,
)
from .sandbox import HardenedDockerSandbox

__all__ = [
    "AdversarialFallbackPolicy",
    "HardenedDockerSandbox",
    "HackFinding",
    "HackVector",
    "HonestReferencePolicy",
    "OpenAICompatiblePolicy",
    "RolloutRunner",
    "RolloutTrace",
    "SandboxRunResult",
    "TaskSpec",
    "TrajectoryAuditor",
    "VerifyResult",
    "VeriGuardEnv",
]
