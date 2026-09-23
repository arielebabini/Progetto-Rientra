#!/usr/bin/env python3
"""
==============================================================================
Experiment RQ1: Master Pipeline Orchestrator (Steps 1.5 – 1.10)
==============================================================================
Description:
  Executes the entire RQ1 experimental protocol sequentially:
    1. Step 1.5  : Automated Pipeline Execution (Morph-KGC + R2RML + SQLite)
    2. Step 1.6  : Asserted Triples Comparison (Precision, Recall, F1)
    3. Step 1.8  : Pellet DL Reasoner Execution in Isolated JVM Environments
    4. Step 1.9  : Inferred Properties Comparison (SWRL Rules & Subsumption)
    5. Step 1.10 : DSS Decision Functions Comparison (GCS, AISA, Suitability)

Usage:
  # Run entire pipeline from start to finish
  ./python-service/.venv/bin/python experiments/rq1/run_all_rq1.py

  # Run pipeline skipping long Pellet reasoning (if already computed)
  ./python-service/.venv/bin/python experiments/rq1/run_all_rq1.py --skip-reasoning

  # Run only a specific step
  ./python-service/.venv/bin/python experiments/rq1/run_all_rq1.py --step 1.10
==============================================================================
"""

import argparse
import subprocess
import sys
import time
from pathlib import Path

RQ1_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = RQ1_DIR.parent.parent
PYTHON_EXE = PROJECT_ROOT / "python-service" / ".venv" / "bin" / "python"
if not PYTHON_EXE.exists():
    PYTHON_EXE = Path(sys.executable)

SCRIPTS_DIR = RQ1_DIR / "scripts"

STEPS = [
    {
        "id": "1.5",
        "name": "Pipeline Materialisation (Morph-KGC ETL)",
        "script": SCRIPTS_DIR / "run_rq1_etl.py",
        "artifacts": ["ontologies/Rientra_etl.rdf"],
    },
    {
        "id": "1.6",
        "name": "Asserted Triples Comparison",
        "script": SCRIPTS_DIR / "compare_asserted.py",
        "artifacts": ["results/rq1_asserted_results.csv"],
    },
    {
        "id": "1.8",
        "name": "Pellet DL Reasoning Execution",
        "script": SCRIPTS_DIR / "run_rq1_reasoning.py",
        "artifacts": ["ontologies/reference_reasoned.rdf", "ontologies/etl_reasoned.rdf"],
    },
    {
        "id": "1.9",
        "name": "Inferred Properties Agreement",
        "script": SCRIPTS_DIR / "compare_inferences.py",
        "artifacts": ["results/rq1_inference_results.csv"],
    },
    {
        "id": "1.10",
        "name": "DSS Endpoints & Decision Functions",
        "script": SCRIPTS_DIR / "compare_dss.py",
        "artifacts": ["results/rq1_dss_results.csv"],
    },
]


def run_step(step_meta: dict) -> tuple[bool, float]:
    step_id = step_meta["id"]
    name = step_meta["name"]
    script_path = step_meta["script"]

    print("\n" + "=" * 80)
    print(f"  >>> RUNNING STEP {step_id}: {name.upper()}")
    print(f"      Script: {script_path.relative_to(PROJECT_ROOT)}")
    print("=" * 80 + "\n", flush=True)

    if not script_path.exists():
        print(f"[ERROR] Script not found: {script_path}", file=sys.stderr)
        return False, 0.0

    t0 = time.time()
    result = subprocess.run([str(PYTHON_EXE), str(script_path)], cwd=str(PROJECT_ROOT))
    elapsed = time.time() - t0

    if result.returncode != 0:
        print(f"\n[ERROR] Step {step_id} failed with exit code {result.returncode}!", file=sys.stderr)
        return False, elapsed

    print(f"\n[OK] Step {step_id} finished successfully in {elapsed:.2f}s.\n", flush=True)
    return True, elapsed


def print_summary_table(results: list[dict], total_elapsed: float) -> None:
    print("\n" + "#" * 80)
    print("  EXPERIMENT RQ1 — MASTER PIPELINE EXECUTION SUMMARY")
    print("#" * 80)
    print(f" {'Step':<6} | {'Step Name':<38} | {'Status':<10} | {'Time (s)':<10}")
    print("-" * 80)

    all_passed = True
    for r in results:
        status_str = "PASS ✓" if r["success"] else "FAIL ✗"
        if not r["success"]:
            all_passed = False
        time_str = f"{r['elapsed']:.2f}s" if r["elapsed"] > 0 else "SKIPPED"
        print(f" {r['id']:<6} | {r['name']:<38} | {status_str:<10} | {time_str:<10}")

    print("-" * 80)
    print(f" Total Pipeline Execution Time: {total_elapsed:.2f} seconds")
    overall_status = "ALL STEPS PASSED SUCCESSFULLY (100% VALIDATED)" if all_passed else "PIPELINE FAILED"
    print(f" Overall Status: {overall_status}")
    print("#" * 80 + "\n")


def main() -> None:
    parser = argparse.ArgumentParser(description="Master orchestrator for Experiment RQ1.")
    parser.add_argument(
        "--skip-reasoning",
        action="store_true",
        help="Skip Step 1.8 (Pellet reasoning) if reasoned models are already present.",
    )
    parser.add_argument(
        "--step",
        type=str,
        choices=["1.5", "1.6", "1.8", "1.9", "1.10"],
        help="Execute only a specific step.",
    )
    args = parser.parse_args()

    print("=" * 80)
    print("  RIENTRA DSS — EXPERIMENT RQ1 MASTER ORCHESTRATOR")
    print("  Pipeline Materialisation Fidelity & Reasoning Equivalence")
    print(f"  Working Directory : {PROJECT_ROOT}")
    print(f"  Python Bin        : {PYTHON_EXE}")
    print("=" * 80)

    steps_to_run = STEPS
    if args.step:
        steps_to_run = [s for s in STEPS if s["id"] == args.step]
    elif args.skip_reasoning:
        steps_to_run = [s for s in STEPS if s["id"] != "1.8"]

    summary_records = []
    overall_t0 = time.time()

    for step_meta in steps_to_run:
        success, elapsed = run_step(step_meta)
        summary_records.append({
            "id": step_meta["id"],
            "name": step_meta["name"],
            "success": success,
            "elapsed": elapsed,
        })
        if not success:
            print(f"\n[FATAL] Aborting pipeline due to failure in step {step_meta['id']}.", file=sys.stderr)
            break

    total_time = time.time() - overall_t0
    print_summary_table(summary_records, total_time)

    if any(not r["success"] for r in summary_records):
        sys.exit(1)


if __name__ == "__main__":
    main()
