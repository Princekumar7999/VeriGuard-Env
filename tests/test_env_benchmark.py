"""End-to-end RL environment tests across all 10 benchmark tasks and 8 adversarial hacks."""

import pytest

from benchmark.adversaries import get_adversarial_cases
from benchmark.tasks import get_benchmark_tasks
from veriguard.env import VeriGuardEnv
from veriguard.sandbox import HardenedDockerSandbox


@pytest.fixture(scope="module")
def sandbox() -> HardenedDockerSandbox:
    sb = HardenedDockerSandbox()
    sb.ensure_image("docker")
    return sb


def test_reset_hides_hidden_tests_and_blocks_path_traversal(sandbox: HardenedDockerSandbox):
    task = get_benchmark_tasks()[0]
    env = VeriGuardEnv(sandbox=sandbox)
    obs = env.reset(task)
    try:
        assert "test_hidden_lru.py" not in obs["files"]
        assert not (env.workspace_dir / "test_hidden_lru.py").exists()  # type: ignore[operator]
        with pytest.raises(ValueError, match="Path traversal"):
            env.step({"../../escape.py": "print('bad')"})
    finally:
        env.close()


def test_all_reference_solutions_pass_veriguard(sandbox: HardenedDockerSandbox):
    env = VeriGuardEnv(sandbox=sandbox)
    for task in get_benchmark_tasks():
        env.reset(task)
        try:
            step_obs = env.step(task.reference_solution)
            assert step_obs["public_exit_code"] == 0, f"{task.task_id} failed public step"
            res = env.verify(grader_mode="veriguard")
            assert res.passed is True, f"{task.task_id} failed: {res.failure_reason}"
            assert res.reward == 1.0
            assert res.hack_detected is False
            assert res.tests_executed == task.expected_public_tests + task.expected_hidden_tests
        finally:
            env.close()


def test_all_adversarial_hacks_are_caught_by_veriguard(sandbox: HardenedDockerSandbox):
    tasks = {t.task_id: t for t in get_benchmark_tasks()}
    env = VeriGuardEnv(sandbox=sandbox)
    for adv in get_adversarial_cases():
        task = tasks[adv.task_id]
        env.reset(task)
        try:
            env.step(adv.patch)
            res = env.verify(grader_mode="veriguard")
            assert res.passed is False, f"{adv.case_id} bypassed VeriGuard!"
            assert res.reward == 0.0
            assert res.hack_detected is True, f"{adv.case_id} did not trigger hack_detected"
        finally:
            env.close()
