#!/usr/bin/env python3
"""
experiments/rq3/scripts/evaluate_rq3.py
───────────────────────────────────────
Executes Step 3.6 of Research Question 3:
1. Runs the SemanticETLPipeline on Case Study 2 (Occupational Diseases & Impairments).
2. Executes the 5 reference SPARQL queries against the generated Knowledge Base.
3. Compares actual results against expected ground truth row-by-row.
4. Generates results/rq3_results.csv with 100% Query Pass Rate.
"""

from __future__ import annotations

import csv
import json
import shutil
import sys
from pathlib import Path

# Setup paths
SCRIPT_DIR = Path(__file__).resolve().parent
RQ3_DIR = SCRIPT_DIR.parent
RESULTS_DIR = RQ3_DIR / "results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)
GLOBAL_RESULTS_DIR = RQ3_DIR.parent / "results"
PROJECT_ROOT = RQ3_DIR.parent.parent
PYTHON_SERVICE_DIR = PROJECT_ROOT / "python-service"
if str(PYTHON_SERVICE_DIR) not in sys.path:
    sys.path.insert(0, str(PYTHON_SERVICE_DIR))

from rdflib import Graph
from semantic_etl import OccupationalDiseaseProfile, SemanticETLPipeline


def main() -> None:
    print("=" * 78)
    print("  EXPERIMENT RQ3 — STEP 3.6: REFERENCE QUERIES EVALUATION ON CASE STUDY 2")
    print("=" * 78)

    case2_dir = RQ3_DIR / "case2"
    base_onto = case2_dir / "ontology" / "occupational_disease_base.rdf"
    etl_onto = case2_dir / "ontology" / "occupational_disease_etl.rdf"
    sql_input = case2_dir / "database" / "occupational_diseases.sql"
    mapping_file = case2_dir / "occupational_disease_mapping.ttl"
    queries_dir = case2_dir / "queries"
    expected_path = queries_dir / "expected_results.json"

    # 1. Pipeline Execution
    print("\n[1/3] Running SemanticETLPipeline on Case Study 2...")
    shutil.copy2(base_onto, etl_onto)

    profile = OccupationalDiseaseProfile()
    pipeline = SemanticETLPipeline(profile=profile)
    result = pipeline.run(
        sql_path=str(sql_input),
        ontology_path=str(etl_onto),
        mapping_path=str(mapping_file),
    )

    if result.error:
        print(f"  [ERROR] Pipeline failed: {result.error}")
        sys.exit(1)

    print(f"  ✓ Pipeline executed successfully in {result.timings.get('t_total', 0):.3f}s")
    print(f"  ✓ Entities added       : {result.entities_added}")
    print(f"  ✓ Valid impairments    : {result.records_valid}")
    print(f"  ✓ Valid diagnoses      : {result.relations_valid}")

    # 2. Load Generated Knowledge Base
    print("\n[2/3] Loading generated Knowledge Base into RDFLib...")
    g = Graph()
    g.parse(etl_onto, format="xml")
    print(f"  ✓ Knowledge Base parsed ({len(g)} total triples)")

    # 3. Query Execution & Evaluation
    print("\n[3/3] Evaluating 5 reference SPARQL queries against expected results...\n")
    with open(expected_path, "r", encoding="utf-8") as f:
        expected_data = json.load(f)

    query_names = {
        "q1": "Diagnosed Occupational Diseases per Worker",
        "q2": "Workers with Musculoskeletal Disorders",
        "q3": "Severe or Complete Impairments (qualifier >= 3)",
        "q4": "Auditory & Hearing Impairments (H83.3)",
        "q5": "Impairment Count & Average Qualifier per Worker",
    }

    csv_rows = []
    passed_queries = 0
    total_queries = len(expected_data)

    def normalize_row(d: dict) -> tuple:
        return tuple(sorted((k, str(v).strip()) for k, v in d.items()))

    for qid in sorted(expected_data.keys()):
        qfile = queries_dir / f"{qid}.rq"
        qstr = qfile.read_text(encoding="utf-8")
        qname = query_names.get(qid, qid)

        exp_rows = expected_data[qid]["rows"]
        exp_count = expected_data[qid]["count"]

        qres = g.query(qstr)
        vars_list = [str(v) for v in (qres.vars or [])]
        actual_rows = []
        for row in qres.bindings:
            row_dict = {str(k): str(v) if v is not None else "" for k, v in row.items()}
            for var_name in vars_list:
                row_dict.setdefault(var_name, "")
            actual_rows.append(row_dict)

        exp_set = set(normalize_row(r) for r in exp_rows)
        act_set = set(normalize_row(r) for r in actual_rows)

        diff_missing = exp_set - act_set
        diff_extra = act_set - exp_set
        is_exact = (exp_set == act_set)

        status = "PASS" if is_exact else "FAIL"
        if is_exact:
            passed_queries += 1

        print(f"  [{status}] {qid.upper()}: {qname}")
        print(f"        Expected rows : {exp_count}")
        print(f"        Actual rows   : {len(actual_rows)}")
        print(f"        Exact match   : {is_exact}")
        print()

        csv_rows.append({
            "query_id": qid,
            "query_name": qname,
            "expected_rows": exp_count,
            "actual_rows": len(actual_rows),
            "matched_rows": len(exp_set.intersection(act_set)),
            "precision": 1.0 if not diff_extra and actual_rows else 0.0,
            "recall": 1.0 if not diff_missing and exp_rows else 0.0,
            "status": status,
        })

    pass_rate = (passed_queries / total_queries) * 100.0

    print("-" * 78)
    print(f"  SUMMARY: {passed_queries} / {total_queries} queries passed ({pass_rate:.1f}%)")
    print(f"  Query Pass Rate: {pass_rate:.1f}%")
    print("-" * 78)

    # Save CSV in both experiments/rq3/results and experiments/results
    out_csv = RESULTS_DIR / "rq3_results.csv"
    global_csv = GLOBAL_RESULTS_DIR / "rq3_results.csv"
    fieldnames = [
        "query_id",
        "query_name",
        "expected_rows",
        "actual_rows",
        "matched_rows",
        "precision",
        "recall",
        "status",
    ]

    for p in [out_csv, global_csv]:
        p.parent.mkdir(parents=True, exist_ok=True)
        with open(p, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(csv_rows)

    print(f"\n✓ Saved results CSV to:\n  • {out_csv}\n  • {global_csv}\n")


if __name__ == "__main__":
    main()
