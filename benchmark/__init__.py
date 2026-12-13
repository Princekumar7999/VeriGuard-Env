"""Benchmark suite of verifiable coding tasks and adversarial reward-hacking vectors."""

from .adversaries import get_adversarial_cases
from .tasks import get_benchmark_tasks

__all__ = ["get_adversarial_cases", "get_benchmark_tasks"]
