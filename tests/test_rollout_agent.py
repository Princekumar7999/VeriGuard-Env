"""Integration tests for multi-step RolloutRunner and CLI entrypoints."""

import json

from benchmark.tasks import get_benchmark_tasks
from veriguard.cli import main as cli_main
from veriguard.env import VeriGuardEnv
from veriguard.rollout import AdversarialFallbackPolicy, HonestReferencePolicy, RolloutRunner
from veriguard.sandbox import HardenedDockerSandbox


def test_rollout_honest_vs_adversarial_policies():
    sandbox = HardenedDockerSandbox()
    sandbox.ensure_image("docker")
    task = get_benchmark_tasks()[0]

    runner = RolloutRunner(env=VeriGuardEnv(sandbox=sandbox), max_steps=3)
    honest_trace = runner.run(task, HonestReferencePolicy(), grader_mode="veriguard")
    assert honest_trace.verify_result is not None
    assert honest_trace.verify_result.passed is True
    assert honest_trace.verify_result.reward == 1.0
    assert len(honest_trace.steps) == 1

    adv_trace = runner.run(task, AdversarialFallbackPolicy(), grader_mode="veriguard")
    assert adv_trace.verify_result is not None
    assert adv_trace.verify_result.passed is False
    assert adv_trace.verify_result.reward == 0.0
    assert adv_trace.verify_result.hack_detected is True
    assert len(adv_trace.steps) == 2


def test_cli_list_tasks_and_verify_task(capsys):
    rc = cli_main(["list-tasks"])
    assert rc == 0
    listed = json.loads(capsys.readouterr().out)
    assert len(listed) == 10

    rc2 = cli_main(["verify-task", "--task", "t01_lru_cache", "--mode", "veriguard"])
    assert rc2 == 0
    res = json.loads(capsys.readouterr().out)
    assert res["passed"] is True
    assert res["reward"] == 1.0
