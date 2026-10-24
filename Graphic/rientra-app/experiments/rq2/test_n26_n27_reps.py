#!/usr/bin/env python3
"""
experiments/rq2/test_n26_n27_reps.py
────────────────────────────────────
Executes 5 independent runs for N=26 and N=27 to provide exact multi-run
replication data for the critical saturation boundary (N_max -> N_fail),
as specifically requested for the paper submission.

Outputs:
  experiments/rq2/results/rq2_n26_n27_5runs.csv
"""

from __future__ import annotations

import csv
import io
import os
import shutil
import sys
import tempfile
import time
from pathlib import Path

# Paths
SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent.parent
PYTHON_SERVICE_DIR = PROJECT_ROOT / "python-service"
EXPERIMENTS_DIR = SCRIPT_DIR.parent
BASE_ONTOLOGY_PATH = EXPERIMENTS_DIR / "base" / "Rientra_base.rdf"
MAPPING_PATH = PYTHON_SERVICE_DIR / "import_workers" / "rientra_mapping.ttl"
RQ1_DATA_SQL = EXPERIMENTS_DIR / "rq1" / "data" / "reference_workers.sql"
OUT_CSV = SCRIPT_DIR / "results" / "rq2_n26_n27_5runs.csv"

if str(PYTHON_SERVICE_DIR) not in sys.path:
    sys.path.insert(0, str(PYTHON_SERVICE_DIR))
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import owlready2
from owlready2 import World, Thing, sync_reasoner_pellet
import owlready2.reasoning as _owl_reasoning
import import_workers.importer as imp
from generate_workers import (
    load_reference_templates,
    generate_dataset_for_n,
    render_sql,
    write_sqlite_db,
)
from find_exact_nmax import setup_owlready_safeguards, restore_owlready_safeguards, DSS_DECISION_SPARQL


def run_single_benchmark(n: int, run_idx: int, templates: list, seed: int = 42, memory_mb: int = 10240) -> dict:
    with tempfile.TemporaryDirectory(prefix=f"rientra_rep_n{n}_r{run_idx}_") as tmpdir:
        tmp_path = Path(tmpdir)
        isolated_rdf = tmp_path / "Rientra_base.rdf"
        shutil.copy2(BASE_ONTOLOGY_PATH, isolated_rdf)
        rdf_text = isolated_rdf.read_text(encoding="utf-8")

        # Generate N workers deterministically (vary seed per run for independent sample or keep fixed)
        # Using seed + run_idx ensures independent synthetic worker profiles across the 5 runs
        current_seed = seed + run_idx
        db_path = tmp_path / f"workers_{n}.db"
        sql_path = tmp_path / f"workers_{n}.sql"
        persons, hcs, jobs = generate_dataset_for_n(n, templates, seed=current_seed)
        sql_content = render_sql(persons, hcs, jobs, n, current_seed)
        sql_path.write_text(sql_content, encoding="utf-8")
        write_sqlite_db(sql_content, db_path)

        orig_setattr, orig_apply_reasoning = setup_owlready_safeguards(memory_mb)

        # 1. Validation & Load
        t0 = time.perf_counter()
        conn = imp._load_sql(str(sql_path))
        known_icf = imp._extract_known_icf(rdf_text)
        known_jobs = imp._extract_known_jobs(str(isolated_rdf))
        val_errors = imp.validate_sql_dataset(conn, rdf_text, known_icf, known_jobs)
        if val_errors:
            conn.close()
            restore_owlready_safeguards(orig_setattr, orig_apply_reasoning)
            raise ValueError(f"Validation failed: {val_errors}")
        all_persons_rows = conn.execute("SELECT person_id FROM person").fetchall()
        new_ids = [imp._sanitize_id(str(r["person_id"]).strip()) for r in all_persons_rows]
        persons_to_process = set(new_ids)
        imp._create_views(conn, known_icf, known_jobs)
        t_val = time.perf_counter() - t0

        # 2. Mapping
        t0 = time.perf_counter()
        imp.ensure_mapping(str(isolated_rdf), str(MAPPING_PATH))
        t_map = time.perf_counter() - t0

        # 3. Morph-KGC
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
        closing_tag = imp.CLOSING_TAG
        injection = (
            "\n\n\n    <!-- ===== PERSONE IMPORTATE (RQ2 5-RUN TEST) ===== -->\n\n"
            + "\n\n".join(blocks) + "\n\n"
        )
        updated_rdf = rdf_text.replace(closing_tag, injection + closing_tag, 1)
        isolated_rdf.write_text(updated_rdf, encoding="utf-8")
        conn.close()
        t_ins = time.perf_counter() - t0

        # 5. Pellet Reasoning
        t0 = time.perf_counter()
        pellet_ok = False
        t_pellet = None
        t_query = None
        triples_post = None
        status = "SUCCESS"

        world = World()
        onto = world.get_ontology(str(isolated_rdf)).load()
        triples_pre = len(world.as_rdflib_graph())

        stderr_buf = io.StringIO()
        try:
            with open(os.devnull, "w") as null_f:
                with onto:
                    sync_reasoner_pellet(
                        x=world,
                        infer_property_values=True,
                        infer_data_property_values=True,
                    )
            triples_post = len(world.as_rdflib_graph())
            t_pellet = time.perf_counter() - t0
            pellet_ok = True

            # 6. DSS Query
            t_q0 = time.perf_counter()
            _ = list(world.sparql(DSS_DECISION_SPARQL))
            t_query = time.perf_counter() - t_q0

        except Exception as pellet_err:
            err_msg = str(pellet_err)
            t_pellet = time.perf_counter() - t0
            if "OutOfMemoryError" in err_msg or "Java heap space" in err_msg:
                status = "OOM_PELLET"
            else:
                status = f"ERROR: {err_msg[:60]}"
        finally:
            restore_owlready_safeguards(orig_setattr, orig_apply_reasoning)

        t_total = t_val + t_map + t_morph + t_ins + (t_pellet or 0) + (t_query or 0)

        return {
            "dimension_N": n,
            "run_index": run_idx,
            "total_workers": 4 + n,
            "triples_pre": triples_pre,
            "triples_post": triples_post if triples_post is not None else "",
            "t_val": round(t_val, 4),
            "t_map": round(t_map, 4),
            "t_morph": round(t_morph, 4),
            "t_ins": round(t_ins, 4),
            "t_pellet": round(t_pellet, 4) if t_pellet is not None else "",
            "t_query": round(t_query, 4) if t_query is not None else "",
            "t_total": round(t_total, 4),
            "status": status,
        }


def main():
    templates = load_reference_templates(RQ1_DATA_SQL)
    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)

    fieldnames = [
        "dimension_N", "run_index", "total_workers", "triples_pre", "triples_post",
        "t_val", "t_map", "t_morph", "t_ins", "t_pellet", "t_query", "t_total", "status"
    ]

    all_rows = []
    print("=" * 80)
    print("  EXECUTING 5 REPETITIONS FOR N=26 (N_max) AND N=27 (N_fail)")
    print("=" * 80)

    for n in [26, 27]:
        print(f"\n--- Testing Dimension N = {n} workers ({4 + n} total in graph) ---")
        for r in range(1, 6):
            print(f"  Run {r}/5 ... ", end="", flush=True)
            res = run_single_benchmark(n, r, templates)
            all_rows.append(res)
            print(f"[{res['status']}] t_morph={res['t_morph']}s, t_pellet={res['t_pellet']}s, t_total={res['t_total']}s")

    with open(OUT_CSV, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(all_rows)

    print("\n" + "=" * 80)
    print(f"✓ Saved 5-run raw replication results to: {OUT_CSV}")
    print("=" * 80)


if __name__ == "__main__":
    main()
