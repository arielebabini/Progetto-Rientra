#!/usr/bin/env python3
"""
==============================================================================
Experiment RQ2: Master Pipeline Orchestrator (Steps 2.1 – 2.5)
==============================================================================
Description:
  Executes the entire RQ2 experimental protocol sequentially:
    1. Step 2.1 : Deterministic Dataset Generation (generate_workers.py)
    2. Step 2.2 : Test Isolation & Non-Accumulation Harness (verify_step2_2.py)
    3. Step 2.3 & 2.4 : Timed Benchmark Suite (benchmark.py)

Usage:
  # Run entire RQ2 pipeline (all sizes, 5 repetitions)
  ./python-service/.venv/bin/python experiments/rq2/run_all_rq2.py

  # Quick verification run (sizes 1 and 5, 1 repetition)
  ./python-service/.venv/bin/python experiments/rq2/run_all_rq2.py --quick

  # Run only a specific step (e.g. 2.2)
  ./python-service/.venv/bin/python experiments/rq2/run_all_rq2.py --step 2.2
==============================================================================
"""

from __future__ import annotations

import argparse
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

RQ2_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = RQ2_DIR.parent.parent
PYTHON_EXE = PROJECT_ROOT / "python-service" / ".venv" / "bin" / "python"
if not PYTHON_EXE.exists():
    PYTHON_EXE = Path(sys.executable)

STEPS = [
    {
        "id": "2.1",
        "name": "Dataset Generation (N in {1, 5, 10, 20, 50, 100})",
        "script": RQ2_DIR / "generate_workers.py",
        "default_args": [],
        "artifacts": [
            "data/workers_1.sql",
            "data/workers_5.sql",
            "data/workers_10.sql",
            "data/workers_20.sql",
            "data/workers_50.sql",
            "data/workers_100.sql",
        ],
    },
    {
        "id": "2.2",
        "name": "Test Isolation & Non-Accumulation Harness",
        "script": RQ2_DIR / "verify_step2_2.py",
        "default_args": ["--all"],
        "artifacts": [],
    },
    {
        "id": "2.3-2.4",
        "name": "Scalability Benchmark Suite (5 Repetitions)",
        "script": RQ2_DIR / "benchmark.py",
        "default_args": ["--sizes", "1", "5", "10", "20", "50", "100", "--repetitions", "5"],
        "artifacts": [
            "rq2_scalability.csv",
            "rq2_scalability_summary.csv",
            "results/rq2_scalability.csv",
            "results/rq2_scalability_summary.csv",
        ],
    },
]


def print_banner(title: str):
    print("\n" + "=" * 80)
    print(f"  {title}")
    print("=" * 80)


def run_step(step_dict: dict[str, Any], extra_args: list[str] | None = None) -> bool:
    print_banner(f"RUNNING STEP {step_dict['id']}: {step_dict['name']}")
    script_path = step_dict["script"]
    cmd = [str(PYTHON_EXE), str(script_path)]
    if extra_args is not None:
        cmd.extend(extra_args)
    else:
        cmd.extend(step_dict["default_args"])

    print(f"Command: {' '.join(cmd)}\n")
    start_time = time.perf_counter()
    res = subprocess.run(cmd)
    elapsed = time.perf_counter() - start_time

    if res.returncode != 0:
        print(f"\n[FAIL] Step {step_dict['id']} exited with return code {res.returncode} (took {elapsed:.2f}s)")
        return False
    print(f"\n[PASS] Step {step_dict['id']} completed successfully in {elapsed:.2f}s")
    return True


def main():
    parser = argparse.ArgumentParser(
        description="Master Orchestrator for Experiment RQ2: Scalability and Runtime Performance Benchmarks."
    )
    parser.add_argument(
        "--step",
        choices=["2.1", "2.2", "2.3-2.4", "2.3", "2.4"],
        default=None,
        help="Run only a specific step of the RQ2 pipeline.",
    )
    parser.add_argument(
        "--quick",
        action="store_true",
        help="Run in quick test mode (sizes 1 and 5 with 1 repetition for benchmark).",
    )
    args = parser.parse_args()

    print_banner("EXPERIMENT RQ2: MASTER PIPELINE ORCHESTRATOR")
    print(f"  Python Interpreter : {PYTHON_EXE}")
    print(f"  RQ2 Directory      : {RQ2_DIR}")
    print(f"  Target Steps       : {args.step or 'All (2.1 -> 2.2 -> 2.3-2.4)'}")
    print(f"  Quick Test Mode    : {args.quick}")
    print("=" * 80)

    overall_start = time.perf_counter()

    for step in STEPS:
        step_id = step["id"]
        if args.step:
            if args.step in ["2.3", "2.4"] and step_id == "2.3-2.4":
                pass
            elif args.step != step_id:
                continue

        extra_args = None
        if args.quick and step_id == "2.3-2.4":
            extra_args = ["--sizes", "1", "5", "--repetitions", "1"]
        elif args.quick and step_id == "2.2":
            extra_args = ["--sizes", "1", "5"]

        success = run_step(step, extra_args)
        if not success:
            print(f"\n[ABORT] Pipeline aborted due to failure at step {step_id}.")
            sys.exit(1)

    overall_elapsed = time.perf_counter() - overall_start
    print_banner("RQ2 EXPERIMENT PIPELINE SUMMARY")
    print(f"All requested steps completed successfully in {overall_elapsed:.2f}s.")
    print("Generated Artifacts:")
    for step in STEPS:
        artifacts = step.get("artifacts", [])
        if isinstance(artifacts, list):
            for art in artifacts:
                art_path = RQ2_DIR / str(art)
                status = "FOUND" if art_path.exists() else "MISSING"
                print(f"  [{status}] {art}")
    print("=" * 80)


if __name__ == "__main__":
    main()
