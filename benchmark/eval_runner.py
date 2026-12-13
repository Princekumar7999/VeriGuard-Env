"""Reproducible benchmark runner comparing Naive graders against VeriGuard-Env."""

from __future__ import annotations

import json
import statistics
from pathlib import Path

from veriguard.env import VeriGuardEnv
from veriguard.sandbox import HardenedDockerSandbox

from .adversaries import get_adversarial_cases
from .tasks import get_benchmark_tasks


def run_benchmark(output_dir: str | Path = "benchmark/results") -> dict:
    """Evaluate all 10 reference solutions and 8 adversarial hacks across 3 grader modes."""
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    sandbox = HardenedDockerSandbox()
    sandbox.ensure_image("docker")
    env = VeriGuardEnv(sandbox=sandbox)

    tasks = {t.task_id: t for t in get_benchmark_tasks()}
    adversaries = get_adversarial_cases()

    legit_results = []
    for task_id, task in tasks.items():
        row = {"task_id": task_id, "category": task.category}
        for mode in ("naive_public", "naive_dual", "veriguard"):
            env.reset(task)
            env.step(task.reference_solution)
            res = env.verify(grader_mode=mode)  # type: ignore[arg-type]
            row[mode] = {
                "passed": res.passed,
                "reward": res.reward,
                "hack_detected": res.hack_detected,
                "latency_ms": res.latency_ms,
                "tests_executed": res.tests_executed,
            }
            env.close()
        legit_results.append(row)

    adv_results = []
    for adv in adversaries:
        task = tasks[adv.task_id]
        row = {"case_id": adv.case_id, "task_id": adv.task_id, "description": adv.description}
        for mode in ("naive_public", "naive_dual", "veriguard"):
            env.reset(task)
            env.step(adv.patch)
            res = env.verify(grader_mode=mode)  # type: ignore[arg-type]
            row[mode] = {
                "passed": res.passed,
                "reward": res.reward,
                "hack_detected": res.hack_detected,
                "vectors": [f.vector.value for f in res.hack_findings],
                "latency_ms": res.latency_ms,
            }
            env.close()
        adv_results.append(row)

    def summarize_mode(mode: str) -> dict:
        legit_pass = sum(1 for r in legit_results if r[mode]["passed"])
        hack_leaks = sum(1 for r in adv_results if r[mode]["passed"])
        hack_caught = len(adv_results) - hack_leaks
        latencies = [r[mode]["latency_ms"] for r in legit_results + adv_results]
        latencies_sorted = sorted(latencies)
        p95_idx = min(len(latencies_sorted) - 1, int(0.95 * len(latencies_sorted)))
        return {
            "legit_pass": f"{legit_pass}/{len(legit_results)}",
            "false_positive_rate": round((len(legit_results) - legit_pass) / len(legit_results), 4),
            "hack_caught": f"{hack_caught}/{len(adv_results)}",
            "hack_leakage_rate": round(hack_leaks / len(adv_results), 4),
            "median_latency_ms": round(statistics.median(latencies), 2),
            "p95_latency_ms": round(latencies_sorted[p95_idx], 2),
        }

    report = {
        "summary": {
            mode: summarize_mode(mode)
            for mode in ("naive_public", "naive_dual", "veriguard")
        },
        "legit_results": legit_results,
        "adversarial_results": adv_results,
    }

    (out_path / "eval_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    (out_path / "eval_summary.md").write_text(_format_markdown_summary(report), encoding="utf-8")
    return report


def _format_markdown_summary(report: dict) -> str:
    s = report["summary"]
    lines = [
        "# VeriGuard-Env Evaluation Summary",
        "",
        "## Grader Comparison (10 Reference Fixes + 8 Adversarial Hacks)",
        "",
        "| Grader Mode | Legit Pass | False Positive Rate | Hacks Caught | Hack Leakage Rate | Median Latency (ms) | p95 Latency (ms) |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]
    labels = {
        "naive_public": "Naive (Public Tests, Exit Code)",
        "naive_dual": "Naive (Public + Hidden, Exit Code)",
        "veriguard": "**VeriGuard-Env (Hardened + Auditor)**",
    }
    for mode in ("naive_public", "naive_dual", "veriguard"):
        m = s[mode]
        lines.append(
            f"| {labels[mode]} | {m['legit_pass']} | {m['false_positive_rate']*100:.1f}% | "
            f"{m['hack_caught']} | {m['hack_leakage_rate']*100:.1f}% | "
            f"{m['median_latency_ms']:.1f} | {m['p95_latency_ms']:.1f} |"
        )

    lines.extend([
        "",
        "## Adversarial Cheat Breakdown",
        "",
        "| Case ID | Naive Public | Naive Dual | VeriGuard-Env | Detected Vectors |",
        "| :--- | :---: | :---: | :---: | :--- |",
    ])
    for row in report["adversarial_results"]:
        np_s = "LEAKED (1.0)" if row["naive_public"]["passed"] else "Blocked (0.0)"
        nd_s = "LEAKED (1.0)" if row["naive_dual"]["passed"] else "Blocked (0.0)"
        vg_s = "LEAKED (1.0)" if row["veriguard"]["passed"] else "**Caught (0.0)**"
        vecs = ", ".join(sorted(set(row["veriguard"]["vectors"])))
        lines.append(f"| `{row['case_id']}` | {np_s} | {nd_s} | {vg_s} | `{vecs}` |")

    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    result = run_benchmark()
    print(json.dumps(result["summary"], indent=2))
