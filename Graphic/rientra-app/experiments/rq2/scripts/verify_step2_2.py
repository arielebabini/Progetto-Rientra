#!/usr/bin/env python3
"""
==============================================================================
Experiment RQ2 — Step 2.2: Test Isolation and Non-Accumulation Harness
==============================================================================
Purpose:
  Validates that each benchmark run starts from a pristine copy of
  `Rientra_base.rdf` in a dedicated, isolated temporary directory.

  Ensures:
    1. Zero accumulation of worker instances from prior runs.
    2. Before each run, the base ontology is strictly identical (verified by MD5 hash).
    3. After each run, the number of newly materialized Person individuals
       exactly matches N (persons_added == N).
    4. The master reference ontology in `experiments/base/Rientra_base.rdf`
       remains completely unmodified and pristine.

Outputs:
  Detailed console report and validation log.

Usage:
  ./python-service/.venv/bin/python experiments/rq2/scripts/verify_step2_2.py [--sizes 1 5 10]
==============================================================================
"""

import argparse
import hashlib
import os
import shutil
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, List

# Path resolution
SCRIPT_DIR = Path(__file__).resolve().parent
RQ2_DIR = SCRIPT_DIR.parent
EXPERIMENTS_DIR = RQ2_DIR.parent
PROJECT_ROOT = EXPERIMENTS_DIR.parent
PYTHON_SERVICE_DIR = PROJECT_ROOT / "python-service"
BASE_ONTOLOGY_PATH = EXPERIMENTS_DIR / "base" / "Rientra_base.rdf"
MAPPING_PATH = PYTHON_SERVICE_DIR / "import_workers" / "rientra_mapping.ttl"
DATA_DIR = RQ2_DIR / "data"

# Ensure python-service is on sys.path
if str(PYTHON_SERVICE_DIR) not in sys.path:
    sys.path.insert(0, str(PYTHON_SERVICE_DIR))

try:
    import rdflib
    from import_workers.importer import import_sql_dataset, ensure_mapping
except ImportError as err:
    print(f"[ERROR] Required dependencies missing: {err}")
    sys.exit(1)


def get_file_md5(file_path: Path) -> str:
    """Computes MD5 hash of a file."""
    hasher = hashlib.md5()
    with open(file_path, "rb") as f:
        while chunk := f.read(65536):
            hasher.update(chunk)
    return hasher.hexdigest()


def count_person_individuals(rdf_path: Path) -> Tuple_Int_List:
    """Parses RDF file and counts FOAF:Person individuals."""
    g = rdflib.Graph()
    g.parse(str(rdf_path), format="xml")
    PERSON_CLASS = rdflib.URIRef("http://www.stiima.cnr.it/FOAF-excerpt#Person")
    person_iris = sorted([str(s) for s in g.subjects(rdflib.RDF.type, PERSON_CLASS)])
    person_ids = [iri.split("#")[-1] for iri in person_iris]
    return len(person_ids), person_ids


# Helper type alias
Tuple_Int_List = tuple[int, list[str]]


def run_isolated_test(
    n: int,
    sql_path: Path,
    base_rdf_path: Path,
    mapping_path: Path,
    expected_base_md5: str
) -> Dict[str, Any]:
    """
    Executes a single benchmark run in an ephemeral temporary directory,
    testing pre-conditions and post-conditions.
    """
    if not sql_path.exists():
        raise FileNotFoundError(f"SQL dataset for N={n} not found: {sql_path}")

    start_time = time.perf_counter()

    with tempfile.TemporaryDirectory(prefix=f"rq2_run_N{n}_") as tmpdir:
        tmp_dir_path = Path(tmpdir)
        isolated_rdf = tmp_dir_path / "Rientra_isolated.rdf"

        # 1. Pristine copy creation
        shutil.copy2(base_rdf_path, isolated_rdf)

        # 2. Pre-run verification: MD5 hash match
        pre_copy_md5 = get_file_md5(isolated_rdf)
        if pre_copy_md5 != expected_base_md5:
            return {
                "n": n,
                "passed": False,
                "error": f"Pre-run MD5 mismatch: expected {expected_base_md5}, got {pre_copy_md5}"
            }

        initial_count, initial_persons = count_person_individuals(isolated_rdf)

        # 3. Execute ETL Pipeline
        result = import_sql_dataset(
            sql_path=str(sql_path),
            ontology_path=str(isolated_rdf),
            mapping_path=str(mapping_path)
        )

        elapsed = time.perf_counter() - start_time

        if result.error:
            return {
                "n": n,
                "passed": False,
                "error": f"Import error: {result.error}",
                "elapsed": elapsed
            }

        # 4. Post-run verification
        final_count, final_persons = count_person_individuals(isolated_rdf)
        new_persons = [p for p in final_persons if p not in initial_persons]

        # Validations
        persons_added_matches_n = (result.persons_added == n)
        diff_matches_n = (final_count - initial_count == n)
        new_list_matches_n = (len(new_persons) == n)
        all_checks_ok = persons_added_matches_n and diff_matches_n and new_list_matches_n

        return {
            "n": n,
            "passed": all_checks_ok,
            "elapsed_s": elapsed,
            "pre_count": initial_count,
            "post_count": final_count,
            "persons_added": result.persons_added,
            "new_persons_count": len(new_persons),
            "new_person_sample": new_persons[:3] + (["..."] if len(new_persons) > 3 else []),
            "diff": final_count - initial_count,
            "pre_md5": pre_copy_md5,
        }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="RQ2 Step 2.2: Test Isolation and Non-Accumulation Harness"
    )
    parser.add_argument(
        "--sizes",
        nargs="+",
        type=int,
        default=[1, 5, 10],
        help="Worker dataset sizes to test (default: [1, 5, 10]; use '--all' for full set)"
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="Test all 6 benchmark sizes [1, 5, 10, 20, 50, 100]"
    )

    args = parser.parse_args()
    test_sizes = [1, 5, 10, 20, 50, 100] if args.all else args.sizes

    print("=" * 82)
    print("  EXPERIMENT RQ2 — STEP 2.2: TEST ISOLATION & NON-ACCUMULATION VERIFICATION")
    print("=" * 82)
    print(f"  Target Run Sizes : {test_sizes}")
    print(f"  Master Base RDF  : {BASE_ONTOLOGY_PATH}")
    print(f"  Mapping TTL      : {MAPPING_PATH}")
    print("-" * 82)

    # 1. Check prerequisites
    if not BASE_ONTOLOGY_PATH.exists():
        print(f"[ERROR] Master baseline ontology missing: {BASE_ONTOLOGY_PATH}")
        sys.exit(1)

    if not MAPPING_PATH.exists():
        print(f"[INFO] Mapping missing. Generating from {BASE_ONTOLOGY_PATH}...")
        ensure_mapping(str(BASE_ONTOLOGY_PATH), str(MAPPING_PATH))

    master_md5_before = get_file_md5(BASE_ONTOLOGY_PATH)
    master_initial_count, master_initial_pids = count_person_individuals(BASE_ONTOLOGY_PATH)

    print("\n[1/3] Master Baseline Integrity Check:")
    print(f"  ✓ Master Base MD5       : {master_md5_before}")
    print(f"  ✓ Master Person Count   : {master_initial_count} ({', '.join(master_initial_pids)})")

    # 2. Sequential isolated runs
    print("\n[2/3] Executing sequential isolated runs (verifying non-accumulation)...")
    results = []
    all_passed = True

    for n in test_sizes:
        sql_file = DATA_DIR / f"workers_{n}.sql"
        if not sql_file.exists():
            print(f"[ERROR] SQL dataset missing: {sql_file}. Run generate_workers.py first!")
            sys.exit(1)

        print(f"\n  ▶ Testing Run N = {n:>3} in isolated ephemeral directory...")
        res = run_isolated_test(
            n=n,
            sql_path=sql_file,
            base_rdf_path=BASE_ONTOLOGY_PATH,
            mapping_path=MAPPING_PATH,
            expected_base_md5=master_md5_before
        )
        results.append(res)

        if not res.get("passed", False):
            all_passed = False
            print(f"    ✗ FAILED: {res.get('error', 'Validation check failed')}")
        else:
            print(f"    ✓ Base before run : {res['pre_count']} persons (MD5 identical)")
            print(f"    ✓ Base after run  : {res['post_count']} persons (+{res['diff']} new Person individuals)")
            print(f"    ✓ Result verified : persons_added = {res['persons_added']} (matches N = {n})")
            print(f"    ✓ Execution time  : {res['elapsed_s']:.2f} s")

    # 3. Post-verification of Master Baseline
    print("\n[3/3] Verifying Master Baseline Immobility:")
    master_md5_after = get_file_md5(BASE_ONTOLOGY_PATH)
    master_post_count, _ = count_person_individuals(BASE_ONTOLOGY_PATH)

    immutability_ok = (master_md5_before == master_md5_after) and (master_initial_count == master_post_count)

    if immutability_ok:
        print(f"  ✓ Master Base untouched: MD5 unchanged ({master_md5_after})")
        print(f"  ✓ Master Person Count  : exactly {master_post_count} (zero pollution)")
    else:
        print(f"  ✗ Master Base MUTATED during runs!")
        all_passed = False

    # Summary table
    print("\n" + "=" * 82)
    print("  STEP 2.2 VERIFICATION SUMMARY TABLE")
    print("=" * 82)
    print(f"  {'N':<5} | {'Pre Count':<10} | {'Post Count':<10} | {'New Persons':<12} | {'Matches N?':<10} | {'Elapsed':<8}")
    print("-" * 82)
    for r in results:
        status_str = "YES (PASS)" if r.get("passed") else "NO (FAIL)"
        print(
            f"  {r['n']:<5} | "
            f"{r['pre_count']:<10} | "
            f"{r['post_count']:<10} | "
            f"{r['new_persons_count']:<12} | "
            f"{status_str:<10} | "
            f"{r['elapsed_s']:>6.2f} s"
        )
    print("=" * 82)

    if all_passed and immutability_ok:
        print("\n✓ STEP 2.2 COMPLETE & VALIDATED:")
        print("  - Each run executed in an independent, isolated temporary directory.")
        print("  - Before every run, the base ontology was 100% identical.")
        print("  - Zero worker accumulation occurred between runs.")
        print("  - Number of new Person individuals exactly matched N for every run.\n")
    else:
        print("\n✗ STEP 2.2 VALIDATION FAILED.\n")
        sys.exit(1)


if __name__ == "__main__":
    main()
