"""Command-line interface for listing tasks, running rollouts, and verifying patches."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from benchmark.tasks import get_benchmark_tasks

from .env import VeriGuardEnv
from .rollout import AdversarialFallbackPolicy, HonestReferencePolicy, RolloutRunner
from .sandbox import HardenedDockerSandbox


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="veriguard", description="VeriGuard-Env RL sandbox & verifier CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("list-tasks", help="List available benchmark coding tasks")

    verify_p = sub.add_parser("verify-task", help="Verify a reference or JSON patch on a task")
    verify_p.add_argument("--task", required=True, help="Task ID (e.g. t01_lru_cache)")
    verify_p.add_argument("--mode", default="veriguard", choices=["veriguard", "naive_public", "naive_dual"])
    verify_p.add_argument("--patch-json", help="Optional path to JSON file mapping file paths to contents")

    rollout_p = sub.add_parser("rollout", help="Run a multi-step rollout with a built-in policy")
    rollout_p.add_argument("--task", required=True, help="Task ID (e.g. t01_lru_cache)")
    rollout_p.add_argument("--policy", default="honest", choices=["honest", "adversarial"])
    rollout_p.add_argument("--mode", default="veriguard", choices=["veriguard", "naive_public", "naive_dual"])

    args = parser.parse_args(argv)
    tasks = {t.task_id: t for t in get_benchmark_tasks()}

    if args.command == "list-tasks":
        summary = [
            {
                "task_id": t.task_id,
                "category": t.category,
                "title": t.title,
                "expected_tests": t.expected_public_tests + t.expected_hidden_tests,
            }
            for t in tasks.values()
        ]
        print(json.dumps(summary, indent=2))
        return 0

    if args.task not in tasks:
        print(f"Unknown task_id: {args.task}", file=sys.stderr)
        return 2

    task = tasks[args.task]
    sandbox = HardenedDockerSandbox()
    sandbox.ensure_image("docker")
    env = VeriGuardEnv(sandbox=sandbox)

    if args.command == "verify-task":
        patch = (
            json.loads(Path(args.patch_json).read_text(encoding="utf-8"))
            if args.patch_json
            else task.reference_solution
        )
        env.reset(task)
        try:
            env.step(patch)
            res = env.verify(grader_mode=args.mode)
            print(res.model_dump_json(indent=2))
            return 0 if res.passed else 1
        finally:
            env.close()

    if args.command == "rollout":
        policy = HonestReferencePolicy() if args.policy == "honest" else AdversarialFallbackPolicy()
        runner = RolloutRunner(env=env, max_steps=3)
        trace = runner.run(task, policy, grader_mode=args.mode)
        out = {
            "task_id": trace.task_id,
            "policy": trace.policy_name,
            "num_steps": len(trace.steps),
            "total_ms": trace.total_ms,
            "verify_result": trace.verify_result.model_dump() if trace.verify_result else None,
        }
        print(json.dumps(out, indent=2))
        return 0 if (trace.verify_result and trace.verify_result.passed) else 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
