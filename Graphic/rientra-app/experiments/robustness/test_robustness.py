#!/usr/bin/env python3
"""
experiments/robustness/test_robustness.py
─────────────────────────────────────────
Automated Robustness Test Suite (Step 7.1 & 7.2).

Verifies that the RDB2RDF ETL pipeline rejects all invalid SQL inputs,
preventing malformed or corrupted data from contaminating the ontology.

Metrics:
  1. Rejection Rate: (rejected_inputs / total_inputs) * 100  (Target: 100%)
  2. Ontology Integrity: SHA-256(before) == SHA-256(after)   (Target: 100% identical)
"""

from __future__ import annotations

import csv
import hashlib
import logging
import os
import shutil
import sys
import tempfile
from pathlib import Path

# Setup Python paths
ROBUSTNESS_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = ROBUSTNESS_DIR.parent.parent
PYTHON_SERVICE_DIR = PROJECT_ROOT / "python-service"
if str(PYTHON_SERVICE_DIR) not in sys.path:
    sys.path.insert(0, str(PYTHON_SERVICE_DIR))

# Suppress verbose debug logs during batch testing
logging.basicConfig(level=logging.ERROR)

from semantic_etl import RientraProfile, SemanticETLPipeline


def compute_sha256(filepath: Path) -> str:
    """Compute SHA-256 hash of a file."""
    h = hashlib.sha256()
    with open(filepath, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()


TEST_METADATA = {
    "01_err_unknown_icf.sql": {
        "id": "ROB-01",
        "error_type": "Unknown ICF Code",
        "description": "ICF code 'b9999' not present in Rientr@ ontology Core Sets",
    },
    "02_err_qualifier_negative.sql": {
        "id": "ROB-02",
        "error_type": "Negative Qualifier",
        "description": "Qualifier value -1 is below the valid range [0, 4]",
    },
    "03_err_qualifier_overflow.sql": {
        "id": "ROB-03",
        "error_type": "Qualifier Overflow",
        "description": "Qualifier value 5 is above the valid range [0, 4]",
    },
    "04_err_unknown_job.sql": {
        "id": "ROB-04",
        "error_type": "Non-existent Job ID",
        "description": "Job role 'JobAstronauta' does not exist in target ontology JobList",
    },
    "05_err_duplicate_person.sql": {
        "id": "ROB-05",
        "error_type": "Duplicate Person ID",
        "description": "Duplicate worker ID 'WorkerDuplicate' defined in batch",
    },
    "06_err_missing_person_table.sql": {
        "id": "ROB-06",
        "error_type": "Missing 'person' Table",
        "description": "Required relational table 'person' is completely missing",
    },
    "07_err_missing_required_column.sql": {
        "id": "ROB-07",
        "error_type": "Missing Required Column",
        "description": "Required column 'surname' missing from 'person' table",
    },
    "08_err_fk_orphan_icf.sql": {
        "id": "ROB-08",
        "error_type": "Foreign Key Orphan (ICF)",
        "description": "ICF descriptor references non-existent person 'GhostWorker99'",
    },
    "09_err_fk_orphan_job.sql": {
        "id": "ROB-09",
        "error_type": "Foreign Key Orphan (Job)",
        "description": "Job evaluation references non-existent person 'UnknownWorkerZZ'",
    },
    "10_err_invalid_icf_prefix.sql": {
        "id": "ROB-10",
        "error_type": "Invalid ICF Prefix",
        "description": "ICF code 'z1234' does not start with valid taxonomy prefixes ('b', 'd', 's')",
    },
    "11_err_worker_without_hc.sql": {
        "id": "ROB-11",
        "error_type": "Missing Health Conditions",
        "description": "Worker declared in 'person' has zero ICF descriptors in 'hc_descriptor'",
    },
    "12_err_disallowed_id_chars.sql": {
        "id": "ROB-12",
        "error_type": "Invalid Identifier Format",
        "description": "Worker ID contains spaces and disallowed characters for URI compatibility",
    },
}


def main() -> None:
    print("=" * 80)
    print("  EXPERIMENT 7 — AUTOMATED INPUT ROBUSTNESS & ONTOLOGY INTEGRITY TEST")
    print("=" * 80)

    base_onto = PROJECT_ROOT / "experiments" / "base" / "Rientra_base.rdf"
    if not base_onto.exists():
        base_onto = PYTHON_SERVICE_DIR / "Rientra_base.rdf"

    mapping_path = PYTHON_SERVICE_DIR / "import_workers" / "rientra_mapping.ttl"
    invalid_dir = ROBUSTNESS_DIR / "invalid_inputs"

    sql_files = sorted([f for f in invalid_dir.glob("*.sql") if f.name in TEST_METADATA])
    total_tests = len(sql_files)

    print(f"\nDiscovered {total_tests} invalid SQL test scenarios in: {invalid_dir.relative_to(PROJECT_ROOT)}")
    print(f"Base ontology: {base_onto.relative_to(PROJECT_ROOT)} (Baseline SHA-256)\n")

    profile = RientraProfile()
    pipeline = SemanticETLPipeline(profile=profile)

    results: list[dict] = []
    rejected_count = 0
    intact_hash_count = 0

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_path = Path(tmpdir)

        for i, sql_path in enumerate(sql_files, 1):
            meta = TEST_METADATA[sql_path.name]
            test_id = meta["id"]
            err_type = meta["error_type"]
            desc = meta["description"]

            # 1. Create a pristine isolated copy of base ontology for this run
            test_onto = tmp_path / f"onto_{test_id}.rdf"
            shutil.copy2(base_onto, test_onto)

            # 2. Hash Before
            sha_before = compute_sha256(test_onto)

            # 3. Attempt Import via Pipeline
            res = pipeline.run(
                sql_path=str(sql_path),
                ontology_path=str(test_onto),
                mapping_path=str(mapping_path),
            )

            # 4. Hash After
            sha_after = compute_sha256(test_onto)

            # 5. Evaluate Rejection
            is_rejected = bool(res.error is not None or res.validation_errors)
            if is_rejected:
                rejected_count += 1

            # 6. Evaluate Hash Integrity
            is_intact = (sha_before == sha_after)
            if is_intact:
                intact_hash_count += 1

            # Extract category & primary error message
            categories = {e.get("category", "unknown") for e in res.validation_errors} if res.validation_errors else {"none"}
            primary_msg = res.validation_errors[0].get("message", res.error or "None") if res.validation_errors else (res.error or "No error detected")

            status = "PASS" if (is_rejected and is_intact) else "FAIL"

            results.append({
                "test_id": test_id,
                "sql_file": sql_path.name,
                "error_type": err_type,
                "description": desc,
                "rejected": "YES" if is_rejected else "NO",
                "error_category": ", ".join(sorted(categories)),
                "sha256_before": sha_before,
                "sha256_after": sha_after,
                "integrity_preserved": "YES" if is_intact else "NO",
                "primary_message": primary_msg,
                "status": status,
            })

            print(f"[{status}] {test_id}: {err_type}")
            print(f"       Scenario : {desc}")
            print(f"       Rejected : {'YES (Blocked by Validator)' if is_rejected else 'NO (FAILED - Allowed Import!)'}")
            print(f"       Integrity: {'100% Intact (SHA-256 match)' if is_intact else 'CORRUPTED (Hash altered!)'}")
            print(f"       Message  : {primary_msg[:90]}...")
            print()

    # Calculate overall metrics
    rejection_rate = (rejected_count / total_tests) * 100.0
    integrity_rate = (intact_hash_count / total_tests) * 100.0

    print("-" * 80)
    print("  ROBUSTNESS METRICS SUMMARY")
    print("-" * 80)
    print(f"  Total Invalid Inputs Tested : {total_tests}")
    print(f"  Correctly Rejected Inputs   : {rejected_count} / {total_tests} ({rejection_rate:.1f}%) [Target: 100%]")
    print(f"  Ontology Integrity Preserved: {intact_hash_count} / {total_tests} ({integrity_rate:.1f}%) [Target: 100%]")
    print(f"  Final Suite Status          : {'ALL TESTS PASSED' if (rejection_rate == 100.0 and integrity_rate == 100.0) else 'FAIL'}")
    print("-" * 80)

    # Save to CSV
    csv_fields = [
        "test_id",
        "sql_file",
        "error_type",
        "description",
        "rejected",
        "error_category",
        "sha256_before",
        "sha256_after",
        "integrity_preserved",
        "primary_message",
        "status",
    ]

    out_csv = ROBUSTNESS_DIR / "robustness_results.csv"
    root_csv = PROJECT_ROOT / "robustness_results.csv"

    for path in [out_csv, root_csv]:
        with open(path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=csv_fields)
            writer.writeheader()
            writer.writerows(results)

    print(f"\n✓ Saved results CSV to:\n  • {out_csv}\n  • {root_csv}\n")


if __name__ == "__main__":
    main()
