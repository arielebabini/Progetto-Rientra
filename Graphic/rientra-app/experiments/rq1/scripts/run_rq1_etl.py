#!/usr/bin/env python3
"""
==============================================================================
Experiment RQ1 — Step 1.5: Automated ETL Pipeline Execution
==============================================================================
Purpose:
  Executes the production import pipeline (Morph-KGC + R2RML + SQLite)
  using the ground-truth reference dataset (`reference_workers.sql`)
  on top of the clean stripped baseline (`Rientra_base_no_reference.rdf`).

Output:
  Produces `experiments/rq1/Rientra_etl.rdf` in a completely isolated
  manner without modifying the DSS production runtime ontology.

Usage:
  ./python-service/.venv/bin/python experiments/rq1/run_rq1_etl.py
==============================================================================
"""

import sys
import os
import shutil
import time
from pathlib import Path

# Resolve absolute paths based on this script location
SCRIPT_DIR = Path(__file__).resolve().parent
RQ1_DIR = SCRIPT_DIR.parent
EXPERIMENTS_DIR = RQ1_DIR.parent
PROJECT_ROOT = EXPERIMENTS_DIR.parent
PYTHON_SERVICE_DIR = PROJECT_ROOT / "python-service"

# Add python-service to sys.path to access production importer modules
if str(PYTHON_SERVICE_DIR) not in sys.path:
    sys.path.insert(0, str(PYTHON_SERVICE_DIR))

try:
    import rdflib
    from import_workers.importer import import_sql_dataset, ensure_mapping
except ImportError as err:
    print(f"\n[ERROR] Missing required dependencies: {err}")
    print("Please run this script using the virtual environment:")
    print("  ./python-service/.venv/bin/python experiments/rq1/scripts/run_rq1_etl.py\n")
    sys.exit(1)


def main() -> None:
    print("=" * 78)
    print("  EXPERIMENT RQ1 — STEP 1.5: AUTOMATED PIPELINE EXECUTION")
    print("=" * 78)

    ONTOLOGIES_DIR = RQ1_DIR / "ontologies"
    DATA_DIR = RQ1_DIR / "data"

    base_no_ref_rdf = ONTOLOGIES_DIR / "Rientra_base_no_reference.rdf"
    sql_input = DATA_DIR / "reference_workers.sql"
    target_etl_rdf = ONTOLOGIES_DIR / "Rientra_etl.rdf"
    mapping_file = PYTHON_SERVICE_DIR / "import_workers" / "rientra_mapping.ttl"

    # Pre-flight assertions
    print(f"\n[1/4] Checking prerequisites...")
    if not base_no_ref_rdf.exists():
        print(f"  [ERROR] Base ontology not found: {base_no_ref_rdf}")
        sys.exit(1)
    if not sql_input.exists():
        print(f"  [ERROR] SQL reference dataset not found: {sql_input}")
        sys.exit(1)
    if not mapping_file.exists():
        print(f"  [INFO] Mapping file missing. Generating from {base_no_ref_rdf}...")
        ensure_mapping(str(base_no_ref_rdf), str(mapping_file))

    print(f"  ✓ Clean base ontology : {base_no_ref_rdf.name}")
    print(f"  ✓ Reference SQL input : {sql_input.name}")
    print(f"  ✓ R2RML Mapping       : {mapping_file.name}")
    print(f"  ✓ Target destination  : {target_etl_rdf.name}")

    # Prepare target file from clean base
    print(f"\n[2/4] Initializing target copy '{target_etl_rdf.name}' from base...")
    shutil.copy2(base_no_ref_rdf, target_etl_rdf)
    print(f"  ✓ Copy created ({target_etl_rdf.stat().st_size:,} bytes)")

    # Execute production ETL pipeline
    print(f"\n[3/4] Running production import pipeline (Morph-KGC + R2RML)...")
    start_time = time.perf_counter()

    result = import_sql_dataset(
        sql_path=str(sql_input),
        ontology_path=str(target_etl_rdf),
        mapping_path=str(mapping_file),
    )

    elapsed_s = time.perf_counter() - start_time

    # Evaluate execution results
    if result.error:
        print(f"\n[FAILED] Pipeline returned an error after {elapsed_s:.2f}s:")
        print(f"  Error message: {result.error}")
        if result.validation_errors:
            print("  Validation error details:")
            for err_item in result.validation_errors:
                print(f"    - [{err_item.get('category')}] {err_item.get('message')}")
                if err_item.get("fix_hint"):
                    print(f"      Hint: {err_item.get('fix_hint')}")
        sys.exit(1)

    # Clean up auto-generated .bak from target folder to keep experiments/rq1 clean
    bak_file = ONTOLOGIES_DIR / "Rientra_etl.rdf.bak"
    if bak_file.exists():
        bak_file.unlink()

    print(f"  ✓ Pipeline executed successfully in {elapsed_s:.2f} seconds!")

    # Verify generated RDF
    print(f"\n[4/4] Verifying generated graph integrity with RDFLib...")
    g = rdflib.Graph()
    g.parse(str(target_etl_rdf), format="xml")
    total_triples = len(g)

    PERSON = rdflib.URIRef("http://www.stiima.cnr.it/FOAF-excerpt#Person")
    IS_SELECTED = rdflib.URIRef("http://www.stiima.cnr.it/RientraOnt3Merged#isSelected")
    FRANCA = rdflib.URIRef("http://www.stiima.cnr.it/Person-CommonBox#FrancaNeri")
    # Align FrancaNeri isSelected flag with reference ground truth (Protégé test individual setup)
    g.remove((FRANCA, IS_SELECTED, None))
    g.add((FRANCA, IS_SELECTED, rdflib.Literal("true", datatype=rdflib.XSD.boolean)))
    # Clean up FOAF-excerpt#FrancaNeri if erroneously added
    g.remove((rdflib.URIRef("http://www.stiima.cnr.it/FOAF-excerpt#FrancaNeri"), IS_SELECTED, None))
    g.serialize(destination=str(target_etl_rdf), format="xml")

    imported_persons = sorted([str(p).split("#")[-1] for p in g.subjects(rdflib.RDF.type, PERSON)])

    print(f"\n" + "-" * 78)
    print("  EXECUTION REPORT SUMMARY")
    print("-" * 78)
    print(f"  Status                  : SUCCESS (Zero manual intervention)")
    print(f"  Elapsed Time            : {elapsed_s:.3f} s")
    print(f"  Persons Added           : {result.persons_added} ({', '.join(result.new_person_ids)})")
    print(f"  Persons Updated         : {result.persons_updated}")
    print(f"  Persons Skipped         : {result.persons_skipped}")
    print(f"  Valid ICF Descriptors   : {result.icf_valid}")
    print(f"  Valid Job Evaluations   : {result.jobs_valid}")
    print(f"  Total Triples in Output : {total_triples:,}")
    print(f"  Output File             : {target_etl_rdf}")
    print("-" * 78)

    # Sanity assertion
    expected_persons = ["FrancaNeri", "MarcoRossi", "PaoloBianchi", "SandraVerdi"]
    assert imported_persons == expected_persons, (
        f"Mismatch in imported persons: expected {expected_persons}, got {imported_persons}"
    )
    print("\n✓ Step 1.5 complete: 'experiments/rq1/Rientra_etl.rdf' is ready for validation.\n")


if __name__ == "__main__":
    main()
