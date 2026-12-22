#!/usr/bin/env python3
"""
==============================================================================
Experiment RQ2 — Step 2.5 Refinement: Exact Nmax Boundary Search
==============================================================================
Purpose:
  Pinpoints the exact threshold N at which the Pellet DL reasoner encounters
  Java heap OutOfMemoryError by testing worker dimensions sequentially
  from N = 21 upwards with step size = 1 (N = 21, 22, 23, ...).

Methodology:
  1. For each N:
     - Synthesizes an authoritative, reproducible SQL dataset using seed = 42.
     - Runs the full pipeline (Validation, Mapping, Morph-KGC, RDF insertion,
       Pellet reasoning with 13 SWRL rules) in a completely isolated tempdir.
  2. Stops at the first N that triggers java.lang.OutOfMemoryError.
  3. Outputs:
     - Exact N_max (last successful dimension before saturation).
     - Exact N_fail (first dimension that saturated heap).
     - Execution records saved to experiments/rq2/results/nmax_search_results.csv.

Usage:
  ./python-service/.venv/bin/python experiments/rq2/scripts/find_exact_nmax.py [--start 21] [--max 50] [--memory 10240]
==============================================================================
"""

import argparse
import contextlib
import csv
import datetime
import io
import logging
import os
import shutil
import sqlite3
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, List, Tuple

# Suppress verbose library logs during benchmark
logging.disable(logging.INFO)
logging.basicConfig(level=logging.WARNING)
for log_name in ["morph_kgc", "rdflib", "owlready2", "urllib3"]:
    logging.getLogger(log_name).setLevel(logging.WARNING)

SCRIPT_DIR = Path(__file__).resolve().parent
RQ2_DIR = SCRIPT_DIR.parent
EXPERIMENTS_DIR = RQ2_DIR.parent
PROJECT_ROOT = EXPERIMENTS_DIR.parent
PYTHON_SERVICE_DIR = PROJECT_ROOT / "python-service"
RESULTS_DIR = RQ2_DIR / "results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)
BASE_ONTOLOGY_PATH = EXPERIMENTS_DIR / "base" / "Rientra_base.rdf"
MAPPING_PATH = PYTHON_SERVICE_DIR / "import_workers" / "rientra_mapping.ttl"
RQ1_DATA_SQL = EXPERIMENTS_DIR / "rq1" / "data" / "reference_workers.sql"

if str(PYTHON_SERVICE_DIR) not in sys.path:
    sys.path.insert(0, str(PYTHON_SERVICE_DIR))
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

try:
    import owlready2
    from owlready2 import World, Thing, sync_reasoner_pellet
    import owlready2.reasoning as _owl_reasoning
    import import_workers.importer as imp
    try:
        from generate_workers import load_reference_templates, generate_dataset_for_n, render_sql, write_sqlite_db
    except ImportError:
        from experiments.rq2.scripts.generate_workers import (  # type: ignore[no-redef]
            load_reference_templates,
            generate_dataset_for_n,
            render_sql,
            write_sqlite_db,
        )
except ImportError as err:
    print(f"[ERROR] Required dependencies missing: {err}")
    sys.exit(1)

CLOSING_TAG = "</rdf:RDF>"
DSS_DECISION_SPARQL = """
PREFIX foaf: <http://www.stiima.cnr.it/FOAF-excerpt#>
PREFIX r3:   <http://www.stiima.cnr.it/RientraOnt3#>
PREFIX rhc:  <http://www.stiima.cnr.it/RientraHC#>
PREFIX jl:   <http://www.stiima.cnr.it/JobList#>
PREFIX sk:   <http://www.stiima.cnr.it/SkAb#>

SELECT ?person ?job ?skab ?score ?bfq ?ap1q WHERE {
    ?person r3:isEvaluatedForJob ?job .
    ?job    jl:requires          ?jde .
    ?jde    jl:concerns          ?skab .
    ?jde    jl:hasScore          ?score .
    ?skab   sk:isTranslatedWithICFCode ?icf .
    ?person rhc:isInHealthCondition ?hc .
    ?hc     rhc:isDescribedBy    ?des .
    ?des    rhc:involvesICFCode  ?icf .
    OPTIONAL { ?des rhc:BFqual  ?bfq }
    OPTIONAL { ?des rhc:AP1qual ?ap1q }
}
"""


def setup_owlready_safeguards(memory_mb: int) -> Tuple[Any, Any]:
    setattr(_owl_reasoning, "JAVA_MEMORY", memory_mb)
    ThingMeta = type(Thing)
    orig_setattr = ThingMeta.__setattr__
    orig_apply_reasoning = _owl_reasoning._apply_reasoning_results

    def patched_setattr(self, name, value):
        if name == "__bases__":
            try:
                orig_setattr(self, name, value)
            except TypeError as exc:
                if "inheritance cycle" not in str(exc):
                    raise
        else:
            orig_setattr(self, name, value)

    def safe_apply_reasoning_results(world, ontology, debug, new_parents, new_equivs, entity_2_type):
        safe_parents = {k: [p for p in v if p is not None] for k, v in new_parents.items() if k is not None}
        safe_equivs = {k: [e for e in v if e is not None] for k, v in new_equivs.items() if k is not None}
        safe_entity_2_type = {k: v for k, v in entity_2_type.items() if k is not None}
        return orig_apply_reasoning(world, ontology, debug, safe_parents, safe_equivs, safe_entity_2_type)

    ThingMeta.__setattr__ = patched_setattr  # type: ignore[assignment]
    setattr(_owl_reasoning, "_apply_reasoning_results", safe_apply_reasoning_results)
    return orig_setattr, orig_apply_reasoning


def restore_owlready_safeguards(orig_setattr, orig_apply_reasoning):
    ThingMeta = type(Thing)
    ThingMeta.__setattr__ = orig_setattr
    setattr(_owl_reasoning, "_apply_reasoning_results", orig_apply_reasoning)


def test_single_n(
    n: int,
    templates: List[Dict[str, Any]],
    seed: int,
    memory_mb: int,
) -> Dict[str, Any]:
    with tempfile.TemporaryDirectory(prefix=f"rientra_search_n{n}_") as tmpdir:
        tmp_path = Path(tmpdir)
        isolated_rdf = tmp_path / "Rientra_base.rdf"
        shutil.copy2(BASE_ONTOLOGY_PATH, isolated_rdf)
        rdf_text = isolated_rdf.read_text(encoding="utf-8")

        # Generate N workers deterministically
        db_path = tmp_path / f"workers_{n}.db"
        sql_path = tmp_path / f"workers_{n}.sql"
        persons, hcs, jobs = generate_dataset_for_n(n, templates, seed=seed)
        sql_content = render_sql(persons, hcs, jobs, n, seed)
        sql_path.write_text(sql_content, encoding="utf-8")
        write_sqlite_db(sql_content, db_path)

        orig_setattr, orig_apply_reasoning = setup_owlready_safeguards(memory_mb)

        # 1. Validation
        t0 = time.perf_counter()
        conn = imp._load_sql(str(sql_path))
        known_icf = imp._extract_known_icf(rdf_text)
        known_jobs = imp._extract_known_jobs(str(isolated_rdf))
        val_errors = imp.validate_sql_dataset(conn, rdf_text, known_icf, known_jobs)
        if val_errors:
            conn.close()
            restore_owlready_safeguards(orig_setattr, orig_apply_reasoning)
            raise ValueError(f"Validation failed for N={n}: {val_errors}")
        all_persons_rows = conn.execute("SELECT person_id FROM person").fetchall()
        new_ids = [imp._sanitize_id(str(r["person_id"]).strip()) for r in all_persons_rows]
        persons_to_process = set(new_ids)
        v_icf_ok, _, v_job_ok, _ = imp._create_views(conn, known_icf, known_jobs)
        t_validation = time.perf_counter() - t0

        # 2. Mapping
        t0 = time.perf_counter()
        imp.ensure_mapping(str(isolated_rdf), str(MAPPING_PATH))
        t_mapping = time.perf_counter() - t0

        # 3. Morph-KGC Materialisation
        t0 = time.perf_counter()
        db_file = imp._export_db_to_file(conn)
        try:
            new_graph = imp._run_r2rml(str(MAPPING_PATH), db_file)
        finally:
            Path(db_file).unlink(missing_ok=True)
        t_morph = time.perf_counter() - t0

        # 4. RDF Insertion
        t0 = time.perf_counter()
        blocks = imp._triples_to_rdfxml_blocks(new_graph, persons_to_process)
        injection = (
            "\n\n\n    <!-- ===== PERSONE IMPORTATE (RQ2 EXACT NMAX SEARCH) ===== -->\n\n"
            + "\n\n".join(blocks) + "\n\n"
        )
        updated_rdf = rdf_text.replace(CLOSING_TAG, injection + CLOSING_TAG, 1)
        isolated_rdf.write_text(updated_rdf, encoding="utf-8")
        conn.close()
        t_insertion = time.perf_counter() - t0

        # 5. Pellet Reasoning
        t0 = time.perf_counter()
        pellet_ok = False
        t_pellet: float | None = None
        t_query: float | None = None
        status = "SUCCESS"
        triples_post: int | None = None

        world = World()
        onto = world.get_ontology(str(isolated_rdf)).load()
        triples_pre = len(world.as_rdflib_graph())

        stderr_buf = io.StringIO()
        try:
            with contextlib.redirect_stderr(stderr_buf):
                with onto:
                    sync_reasoner_pellet(
                        x=world,
                        infer_property_values=True,
                        infer_data_property_values=True,
                    )
            triples_post = len(world.as_rdflib_graph())
            t_pellet = time.perf_counter() - t0
            pellet_ok = True

            # 6. DSS Query Execution
            t_q0 = time.perf_counter()
            with contextlib.redirect_stderr(stderr_buf):
                _ = list(world.sparql(DSS_DECISION_SPARQL))
            t_query = time.perf_counter() - t_q0

        except Exception as pellet_err:
            err_msg = str(pellet_err)
            if "OutOfMemoryError" in err_msg or "Java heap space" in err_msg:
                status = "OOM_PELLET"
            else:
                status = f"PELLET_ERROR ({err_msg[:60]})"
        finally:
            world.close()
            restore_owlready_safeguards(orig_setattr, orig_apply_reasoning)

        t_total: float | None = None
        if pellet_ok and t_pellet is not None and t_query is not None:
            t_total = t_validation + t_mapping + t_morph + t_insertion + t_pellet + t_query

        return {
            "dimension_N": n,
            "total_workers": 4 + n,
            "icf_descriptors": len(hcs),
            "job_evaluations": len(jobs),
            "triples_pre": triples_pre,
            "triples_post": triples_post if triples_post is not None else "",
            "t_validation": round(t_validation, 3),
            "t_morph": round(t_morph, 3),
            "t_insertion": round(t_insertion, 3),
            "t_pellet": round(t_pellet, 3) if t_pellet is not None else "",
            "t_query": round(t_query, 3) if t_query is not None else "",
            "t_total": round(t_total, 3) if t_total is not None else "",
            "status": status,
            "pellet_ok": pellet_ok,
        }


def main():
    parser = argparse.ArgumentParser(
        description="Search for exact Nmax where Pellet encounters OutOfMemoryError (step = 1)."
    )
    parser.add_argument("--start", type=int, default=21, help="Starting N dimension (default: 21)")
    parser.add_argument("--max", type=int, default=45, help="Maximum N dimension to explore (default: 45)")
    parser.add_argument("--memory", type=int, default=10240, help="JVM Heap memory in MB (default: 10240)")
    parser.add_argument("--seed", type=int, default=42, help="Random seed (default: 42)")
    args = parser.parse_args()

    print("=" * 82)
    print("  EXPERIMENT RQ2 — STEP 2.5: EXACT NMAX SATURATION BOUNDARY SEARCH (STEP = 1)")
    print("=" * 82)
    print(f"  Search Range     : N = {args.start} -> {args.max} (step = 1)")
    print(f"  JVM Heap Memory  : {args.memory} MB ({args.memory / 1024:.1f} GB)")
    print(f"  Random Seed      : {args.seed}")
    print(f"  Base Master RDF  : {BASE_ONTOLOGY_PATH.name}")
    print("-" * 82)

    templates = load_reference_templates(RQ1_DATA_SQL)
    print(f"Loaded {len(templates)} canonical worker templates.\n")

    results = []
    exact_nmax = None
    exact_nfail = None

    search_start = time.perf_counter()

    for n in range(args.start, args.max + 1):
        print(f"▶ Testing N = {n:>2} workers ({4 + n:>2} total in ontology)... ", end="", flush=True)
        res = test_single_n(n, templates, seed=args.seed, memory_mb=args.memory)
        results.append(res)

        if res["pellet_ok"]:
            print(
                f"✓ SUCCESS | Total: {res['t_total']:>5.2f}s "
                f"(ETL: {res['t_morph']:>4.2f}s, Pellet: {res['t_pellet']:>5.2f}s, Query: {res['t_query']:>4.2f}s) "
                f"| Triples: {res['triples_pre']:,}"
            )
            exact_nmax = n
        else:
            print(f"✗ FAILED: {res['status']}")
            exact_nfail = n
            break

    total_search_time = time.perf_counter() - search_start

    # Export results to CSV
    csv_path = RESULTS_DIR / "nmax_search_results.csv"
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        fieldnames = [
            "dimension_N", "total_workers", "icf_descriptors", "job_evaluations",
            "triples_pre", "triples_post", "t_validation", "t_morph", "t_insertion",
            "t_pellet", "t_query", "t_total", "status"
        ]
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(results)

    print("\n" + "=" * 82)
    print("  EXACT BOUNDARY SEARCH SUMMARY REPORT")
    print("=" * 82)
    print(f"{'N':<4} | {'Total':<6} | {'Triples Pre':<12} | {'t_morph':<8} | {'t_pellet':<9} | {'t_total':<8} | {'Status'}")
    print("-" * 82)
    for r in results:
        t_morph_str = f"{r['t_morph']:.2f}s"
        t_pellet_str = f"{r['t_pellet']:.2f}s" if r['t_pellet'] else "N/A"
        t_total_str = f"{r['t_total']:.2f}s" if r['t_total'] else "N/A"
        print(f"{r['dimension_N']:<4} | {r['total_workers']:<6} | {str(r['triples_pre']):<12} | {t_morph_str:<8} | {t_pellet_str:<9} | {t_total_str:<8} | {r['status']}")

    print("=" * 82)
    if exact_nfail is not None:
        if exact_nmax is not None:
            print(f"  ★ EXACT MAXIMUM VIABLE DIMENSION (N_max)  : N = {exact_nmax} workers ({4 + exact_nmax} total in graph)")
        else:
            print(f"  ★ EXACT MAXIMUM VIABLE DIMENSION (N_max)  : N < {args.start} (failed on first tested dimension)")
        print(f"  ★ EXACT FIRST SATURATION POINT (N_fail)   : N = {exact_nfail} workers (triggered OutOfMemoryError)")
        print(f"  ★ Search duration                         : {total_search_time:.1f} seconds")
    else:
        print(f"  All tested dimensions up to N = {args.max} succeeded. Saturation point is > {args.max}.")
    print(f"  Results saved to : {csv_path}")
    print("=" * 82 + "\n")


if __name__ == "__main__":
    main()
