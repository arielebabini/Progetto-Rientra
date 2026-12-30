#!/usr/bin/env python3
"""
==============================================================================
Experiment RQ2 (Extension): Isolated Per-Worker ETL & Pellet Reasoning
==============================================================================
Purpose:
  1. Phase 1 — Concordance check on the 4 original profiles
     (FrancaNeri, MarcoRossi, PaoloBianchi, SandraVerdi):
     Runs ETL + Pellet + DSS evaluation strictly ONE WORKER AT A TIME
     from a worker-free base ontology (`Rientra_base_no_reference.rdf`),
     and compares all 144 (worker x job) evaluations against the monolithic
     RQ1 ground truth (`experiments/rq1/results/rq1_dss_results.csv`).

  2. Phase 2 — Extended scalability beyond the 31-worker monolithic limit:
     Evaluates N = 50 and N = 100 workers (plus optionally N = 40 / custom SQL)
     strictly ONE WORKER AT A TIME, recording per-worker timings, triple
     counts (pre/post Pellet), total elapsed times, and any failures.

Outputs (in experiments/rq2/results/isolated_per_worker/):
  - rq2_isolated_4orig_agreement.csv   (144-pair comparison vs monolithic RQ1)
  - rq2_isolated_per_worker_runs.csv   (per-worker timing, triples & status log)
  - rq2_isolated_summary.csv           (aggregate statistics per workload)
  - rq2_isolated_config.json           (run configuration, timings & errors)
==============================================================================
"""

from __future__ import annotations

import argparse
import contextlib
import csv
import datetime
import importlib.metadata
import io
import json
import logging
import os
import platform
import shutil
import sqlite3
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

import numpy as np
import rdflib

# Suppress noisy library logs during benchmark
logging.disable(logging.INFO)
logging.basicConfig(level=logging.WARNING)
for _log in ("morph_kgc", "rdflib", "owlready2", "urllib3"):
    logging.getLogger(_log).setLevel(logging.WARNING)

SCRIPT_DIR = Path(__file__).resolve().parent
RQ2_DIR = SCRIPT_DIR.parent.parent
EXPERIMENTS_DIR = RQ2_DIR.parent
PROJECT_ROOT = EXPERIMENTS_DIR.parent
PYTHON_SERVICE_DIR = PROJECT_ROOT / "python-service"

if str(PYTHON_SERVICE_DIR) not in sys.path:
    sys.path.insert(0, str(PYTHON_SERVICE_DIR))

import owlready2
from owlready2 import Thing, World, sync_reasoner_pellet
import owlready2.reasoning as _owl_reasoning
import import_workers.importer as imp
import reasoner

CLEAN_BASE_RDF = EXPERIMENTS_DIR / "rq1" / "ontologies" / "Rientra_base_no_reference.rdf"
REF_WORKERS_SQL = EXPERIMENTS_DIR / "rq1" / "data" / "reference_workers.sql"
ORIG_RQ1_DSS_CSV = EXPERIMENTS_DIR / "rq1" / "results" / "rq1_dss_results.csv"
MAPPING_PATH = PYTHON_SERVICE_DIR / "import_workers" / "rientra_mapping.ttl"
DATA_DIR = RQ2_DIR / "data"
RESULTS_DIR = RQ2_DIR / "results" / "isolated_per_worker"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)

DEFAULT_JAVA_MEMORY_MB = 4096
IS_SELECTED = rdflib.URIRef("http://www.stiima.cnr.it/RientraOnt3Merged#isSelected")

DSS_DECISION_SPARQL = f"""
SELECT ?person ?job ?skab ?score ?bfq ?ap1q WHERE {{
    ?person <{reasoner.IRI_IS_EVAL_JOB}> ?job .
    ?job    <{reasoner.IRI_REQUIRES}>    ?jde .
    ?jde    <{reasoner.IRI_CONCERNS}>    ?skab .
    ?jde    <{reasoner.IRI_HAS_SCORE}>   ?score .
    ?skab   <{reasoner.IRI_IS_TRANSL}>   ?icf .
    ?person <{reasoner.IRI_IS_IN_HC}>    ?hc .
    ?hc     <{reasoner.IRI_IS_DESCRIBED_BY}> ?des .
    ?des    <{reasoner.IRI_INVOLVES_ICF}>    ?icf .
    OPTIONAL {{ ?des <{reasoner.IRI_BFQUAL}>  ?bfq  }}
    OPTIONAL {{ ?des <{reasoner.IRI_AP1QUAL}> ?ap1q }}
}}
"""


def setup_owlready_safeguards(java_mem_mb: int) -> tuple[Any, Any]:
    setattr(_owl_reasoning, "JAVA_MEMORY", int(os.environ.get("PELLET_JAVA_MEMORY", str(java_mem_mb))))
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


def restore_owlready_safeguards(orig_setattr: Any, orig_apply_reasoning: Any) -> None:
    ThingMeta = type(Thing)
    ThingMeta.__setattr__ = orig_setattr  # type: ignore[assignment]
    setattr(_owl_reasoning, "_apply_reasoning_results", orig_apply_reasoning)


def split_sql_by_worker(sql_path: Path) -> list[tuple[str, str]]:
    """Load an SQL dataset into memory and produce one standalone SQL script per worker."""
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.executescript(sql_path.read_text(encoding="utf-8"))

    persons = conn.execute(
        "SELECT person_id, first_name, surname, TIN, city, country, zip_code, birthday "
        "FROM person ORDER BY person_id"
    ).fetchall()

    schema_sql = """
CREATE TABLE IF NOT EXISTS person (
    person_id TEXT PRIMARY KEY,
    first_name TEXT NOT NULL,
    surname TEXT NOT NULL,
    TIN TEXT,
    city TEXT,
    country TEXT,
    zip_code INT,
    birthday TEXT
);
CREATE TABLE IF NOT EXISTS hc_descriptor (
    person_id TEXT NOT NULL,
    icf_code TEXT NOT NULL,
    qualifier INT NOT NULL
);
CREATE TABLE IF NOT EXISTS job_evaluation (
    person_id TEXT NOT NULL,
    job_id TEXT NOT NULL
);
"""

    def q(val: Any) -> str:
        if val is None:
            return "NULL"
        return "'" + str(val).replace("'", "''") + "'"

    per_worker_sql: list[tuple[str, str]] = []
    for p in persons:
        pid = str(p["person_id"])
        lines = [schema_sql]
        z = "NULL" if p["zip_code"] is None else str(int(p["zip_code"]))
        lines.append(
            "INSERT INTO person (person_id, first_name, surname, TIN, city, country, zip_code, birthday) VALUES "
            f"({q(pid)}, {q(p['first_name'])}, {q(p['surname'])}, {q(p['TIN'])}, "
            f"{q(p['city'])}, {q(p['country'])}, {z}, {q(p['birthday'])});"
        )
        hcs = conn.execute(
            "SELECT icf_code, qualifier FROM hc_descriptor WHERE person_id = ? ORDER BY icf_code",
            (pid,),
        ).fetchall()
        if hcs:
            vals = ", ".join(f"({q(pid)}, {q(r['icf_code'])}, {int(r['qualifier'])})" for r in hcs)
            lines.append(f"INSERT INTO hc_descriptor (person_id, icf_code, qualifier) VALUES {vals};")

        jobs = conn.execute(
            "SELECT job_id FROM job_evaluation WHERE person_id = ? ORDER BY job_id",
            (pid,),
        ).fetchall()
        if jobs:
            vals = ", ".join(f"({q(pid)}, {q(r['job_id'])})" for r in jobs)
            lines.append(f"INSERT INTO job_evaluation (person_id, job_id) VALUES {vals};")

        per_worker_sql.append((pid, "\n".join(lines)))

    conn.close()
    return per_worker_sql


def run_single_worker_isolated(
    workload_label: str,
    worker_index: int,
    worker_id: str,
    worker_sql: str,
    base_rdf_path: Path,
    mapping_path: Path,
    java_mem_mb: int = DEFAULT_JAVA_MEMORY_MB,
) -> tuple[dict[str, Any], dict[tuple[str, str], dict[str, Any]]]:
    """
    Execute the complete ETL + Pellet reasoning + DSS query pipeline for ONE single
    worker in an isolated temporary directory and Owlready2 World, then discard it.
    """
    orig_setattr, orig_apply_reasoning = setup_owlready_safeguards(java_mem_mb)
    t_overall_start = time.perf_counter()

    triples_pre: int | None = None
    triples_post: int | None = None
    t_etl = 0.0
    t_pellet: float | None = None
    t_query: float | None = None
    matches_evaluated = 0
    status = "SUCCESS"
    dss_results: dict[tuple[str, str], dict[str, Any]] = {}

    try:
        with tempfile.TemporaryDirectory(prefix=f"rq2_iso_{worker_id}_") as tmpdir:
            tmp = Path(tmpdir)
            iso_sql = tmp / f"{worker_id}.sql"
            iso_rdf = tmp / "Rientra_single.rdf"
            iso_sql.write_text(worker_sql, encoding="utf-8")
            shutil.copy2(base_rdf_path, iso_rdf)

            # 1. ETL for this single worker
            t0 = time.perf_counter()
            res = imp.import_sql_dataset(
                sql_path=str(iso_sql),
                ontology_path=str(iso_rdf),
                mapping_path=str(mapping_path),
            )
            if res.error:
                status = f"ETL_ERROR: {res.error[:80]}"
                return (
                    {
                        "workload": workload_label,
                        "worker_index": worker_index,
                        "worker_id": worker_id,
                        "triples_pre_pellet": "",
                        "triples_post_pellet": "",
                        "inferred_triples": "",
                        "matches_evaluated": 0,
                        "t_etl_s": round(time.perf_counter() - t0, 4),
                        "t_pellet_s": "",
                        "t_query_s": "",
                        "t_worker_total_s": round(time.perf_counter() - t_overall_start, 4),
                        "status": status,
                    },
                    dss_results,
                )

            # Mark this isolated worker as selected so SWRL criticality rules also fire
            g = rdflib.Graph().parse(str(iso_rdf), format="xml")
            p_uri = rdflib.URIRef(f"http://www.stiima.cnr.it/Person-CommonBox#{worker_id}")
            g.remove((p_uri, IS_SELECTED, None))
            g.add((p_uri, IS_SELECTED, rdflib.Literal("true", datatype=rdflib.XSD.boolean)))
            g.serialize(destination=str(iso_rdf), format="xml")
            t_etl = time.perf_counter() - t0

            # 2. Pellet Reasoning in a fresh World
            world = World()
            try:
                onto = world.get_ontology(str(iso_rdf)).load()
                triples_pre = len(world.as_rdflib_graph())

                t_p0 = time.perf_counter()
                stderr_buf = io.StringIO()
                with contextlib.redirect_stderr(stderr_buf):
                    with onto:
                        sync_reasoner_pellet(
                            x=world,
                            infer_property_values=True,
                            infer_data_property_values=True,
                        )
                t_pellet = time.perf_counter() - t_p0
                triples_post = len(world.as_rdflib_graph())

                # 3. DSS Query Evaluation
                t_q0 = time.perf_counter()
                with contextlib.redirect_stderr(stderr_buf):
                    rows = list(world.sparql(DSS_DECISION_SPARQL))

                agg: dict[tuple[str, str], dict[str, dict[str, int]]] = {}
                for person, job, skab, score_raw, bfq_raw, ap1q_raw in rows:
                    p_id = reasoner.local_name(person)
                    j_id = reasoner.local_name(job)
                    s_id = reasoner.local_name(skab)
                    score = int(score_raw) if score_raw is not None else 0
                    bfq = int(bfq_raw) if bfq_raw is not None else 0
                    ap1q = int(ap1q_raw) if ap1q_raw is not None else 0
                    qual = max(bfq, ap1q)
                    key = (p_id, j_id)
                    agg.setdefault(key, {})
                    prev = agg[key].get(s_id)
                    if prev is None or qual > prev["qual"]:
                        agg[key][s_id] = {"score": score, "qual": qual}

                for key, skabs in agg.items():
                    cs_values = []
                    cs_by_skab = {}
                    for s_id, entry in skabs.items():
                        cs = entry["qual"] * reasoner._score_to_anchor(entry["score"])
                        cs_values.append(cs)
                        cs_by_skab[s_id] = cs
                    n_tot = len(cs_values)
                    n_crit = sum(1 for cs in cs_values if cs > 0)
                    sum_norm = sum(cs / 12.0 for cs in cs_values)
                    gcs = (sum_norm / n_tot) * 100.0 if n_tot > 0 else 0.0
                    aisa = (n_crit / n_tot) * 100.0 if n_tot > 0 else 0.0
                    suit, _ = reasoner.job_suitability(gcs, aisa)
                    dss_results[key] = {
                        "gcs_pct": gcs,
                        "aisa_pct": aisa,
                        "suitability": suit,
                        "n_total": n_tot,
                        "cs_by_skab": cs_by_skab,
                    }

                matches_evaluated = len(dss_results)
                t_query = time.perf_counter() - t_q0
            except Exception as exc:
                err_msg = str(exc)
                if "OutOfMemoryError" in err_msg or "Java heap space" in err_msg:
                    status = "OOM_PELLET"
                else:
                    status = f"PELLET_ERROR: {err_msg[:80]}"
            finally:
                world.close()
    finally:
        restore_owlready_safeguards(orig_setattr, orig_apply_reasoning)

    t_total = time.perf_counter() - t_overall_start
    row_rec = {
        "workload": workload_label,
        "worker_index": worker_index,
        "worker_id": worker_id,
        "triples_pre_pellet": triples_pre if triples_pre is not None else "",
        "triples_post_pellet": triples_post if triples_post is not None else "",
        "inferred_triples": (triples_post - triples_pre) if (triples_post is not None and triples_pre is not None) else "",
        "matches_evaluated": matches_evaluated,
        "t_etl_s": round(t_etl, 4),
        "t_pellet_s": round(t_pellet, 4) if t_pellet is not None else "",
        "t_query_s": round(t_query, 4) if t_query is not None else "",
        "t_worker_total_s": round(t_total, 4),
        "status": status,
    }
    return row_rec, dss_results


def verify_original_4_concordance(all_dss: dict[tuple[str, str], dict[str, Any]]) -> dict[str, Any]:
    """Compare isolated 1-by-1 evaluations of the 4 original workers vs monolithic RQ1 ground truth."""
    orig_rows: dict[tuple[str, str], dict[str, str]] = {}
    with open(ORIG_RQ1_DSS_CSV, "r", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            orig_rows[(row["worker_id"], row["job_id"])] = row

    out_csv = RESULTS_DIR / "rq2_isolated_4orig_agreement.csv"
    comp_rows: list[dict[str, Any]] = []
    max_gcs_diff = 0.0
    max_aisa_diff = 0.0
    suit_matches = 0

    for key in sorted(orig_rows):
        orig = orig_rows[key]
        iso = all_dss.get(key)
        assert iso is not None, f"Missing isolated DSS result for {key}"
        gcs_iso_r = round(iso["gcs_pct"], 4)
        aisa_iso_r = round(iso["aisa_pct"], 4)
        gcs_orig = float(orig["ref_gcs_pct"])
        aisa_orig = float(orig["ref_aisa_pct"])
        gd = abs(gcs_iso_r - gcs_orig)
        ad = abs(aisa_iso_r - aisa_orig)
        max_gcs_diff = max(max_gcs_diff, gd)
        max_aisa_diff = max(max_aisa_diff, ad)
        s_ok = iso["suitability"] == orig["ref_suitability"]
        if s_ok:
            suit_matches += 1
        comp_rows.append({
            "worker_id": key[0],
            "job_id": key[1],
            "monolithic_gcs_pct": orig["ref_gcs_pct"],
            "isolated_gcs_pct": f"{iso['gcs_pct']:.4f}",
            "abs_diff_gcs": f"{gd:.6f}",
            "monolithic_aisa_pct": orig["ref_aisa_pct"],
            "isolated_aisa_pct": f"{iso['aisa_pct']:.4f}",
            "abs_diff_aisa": f"{ad:.6f}",
            "monolithic_suitability": orig["ref_suitability"],
            "isolated_suitability": iso["suitability"],
            "suitability_match": s_ok,
            "agreement_ok": s_ok and gd <= 1e-6 and ad <= 1e-6,
        })

    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(comp_rows[0].keys()))
        writer.writeheader()
        writer.writerows(comp_rows)

    return {
        "pairs_checked": len(comp_rows),
        "suit_matches": suit_matches,
        "max_gcs_diff": max_gcs_diff,
        "max_aisa_diff": max_aisa_diff,
        "csv_path": out_csv,
    }


def summarize_workload(label: str, recs: list[dict[str, Any]], wall_elapsed_s: float) -> dict[str, Any]:
    success_recs = [r for r in recs if r["status"] == "SUCCESS"]
    fail_recs = [r for r in recs if r["status"] != "SUCCESS"]

    def stats(col: str) -> tuple[float, float, float, float, float]:
        vals = np.array([float(r[col]) for r in success_recs], dtype=float)
        if len(vals) == 0:
            return (0.0, 0.0, 0.0, 0.0, 0.0)
        return (
            float(np.sum(vals)),
            float(np.median(vals)),
            float(np.mean(vals)),
            float(np.min(vals)),
            float(np.max(vals)),
        )

    etl_sum, etl_med, _, _, _ = stats("t_etl_s")
    pel_sum, pel_med, pel_mean, pel_min, pel_max = stats("t_pellet_s")
    qry_sum, qry_med, _, _, _ = stats("t_query_s")
    tot_sum, tot_med, tot_mean, tot_min, tot_max = stats("t_worker_total_s")
    pre_med = float(np.median([int(r["triples_pre_pellet"]) for r in success_recs])) if success_recs else 0
    post_med = float(np.median([int(r["triples_post_pellet"]) for r in success_recs])) if success_recs else 0
    inf_med = float(np.median([int(r["inferred_triples"]) for r in success_recs])) if success_recs else 0

    return {
        "workload": label,
        "workers_total": len(recs),
        "workers_succeeded": len(success_recs),
        "workers_failed": len(fail_recs),
        "total_matches_evaluated": sum(int(r["matches_evaluated"]) for r in success_recs),
        "wall_clock_total_s": round(wall_elapsed_s, 4),
        "sum_t_etl_s": round(etl_sum, 4),
        "sum_t_pellet_s": round(pel_sum, 4),
        "sum_t_query_s": round(qry_sum, 4),
        "sum_t_worker_total_s": round(tot_sum, 4),
        "median_t_etl_s": round(etl_med, 4),
        "median_t_pellet_s": round(pel_med, 4),
        "mean_t_pellet_s": round(pel_mean, 4),
        "min_t_pellet_s": round(pel_min, 4),
        "max_t_pellet_s": round(pel_max, 4),
        "median_t_query_s": round(qry_med, 4),
        "median_t_worker_total_s": round(tot_med, 4),
        "mean_t_worker_total_s": round(tot_mean, 4),
        "min_t_worker_total_s": round(tot_min, 4),
        "max_t_worker_total_s": round(tot_max, 4),
        "median_triples_pre": int(pre_med),
        "median_triples_post": int(post_med),
        "median_inferred_triples": int(inf_med),
    }


def run_workload(label: str, sql_path: Path, java_mem_mb: int) -> tuple[list[dict[str, Any]], dict[tuple[str, str], dict[str, Any]], float]:
    workers = split_sql_by_worker(sql_path)
    print(f"\n>>> Starting workload '{label}' ({len(workers)} workers from {sql_path.name})...", flush=True)
    imp.ensure_mapping(str(CLEAN_BASE_RDF), str(MAPPING_PATH))

    recs: list[dict[str, Any]] = []
    all_dss: dict[tuple[str, str], dict[str, Any]] = {}
    t_wall0 = time.perf_counter()

    for idx, (wid, wsql) in enumerate(workers, 1):
        rec, dss = run_single_worker_isolated(
            workload_label=label,
            worker_index=idx,
            worker_id=wid,
            worker_sql=wsql,
            base_rdf_path=CLEAN_BASE_RDF,
            mapping_path=MAPPING_PATH,
            java_mem_mb=java_mem_mb,
        )
        recs.append(rec)
        all_dss.update(dss)
        print(
            f"  [{idx:>3}/{len(workers)}] {wid:<14} | {rec['status']:<7} | "
            f"pre={rec['triples_pre_pellet']} post={rec['triples_post_pellet']} (+{rec['inferred_triples']}) | "
            f"pellet={rec['t_pellet_s']}s total={rec['t_worker_total_s']}s | matches={rec['matches_evaluated']}",
            flush=True,
        )

    wall_s = time.perf_counter() - t_wall0
    return recs, all_dss, wall_s


def main() -> None:
    parser = argparse.ArgumentParser(description="RQ2 Isolated Per-Worker Reasoning Benchmark")
    parser.add_argument(
        "--extend-sizes",
        type=int,
        nargs="*",
        default=[50, 100],
        help="Extended workload sizes to run after validating the 4 original workers (default: 50 100; pass empty to only verify 4).",
    )
    parser.add_argument("--skip-4", action="store_true", help="Skip Phase 1 (4_original).")
    parser.add_argument("--merge-existing", action="store_true", help="Preserve prior workloads from existing CSVs and replace/append new ones.")
    parser.add_argument("--java-mem", type=int, default=DEFAULT_JAVA_MEMORY_MB)
    args = parser.parse_args()

    runs_csv = RESULTS_DIR / "rq2_isolated_per_worker_runs.csv"
    summary_csv = RESULTS_DIR / "rq2_isolated_summary.csv"

    all_runs: list[dict[str, Any]] = []
    summaries: list[dict[str, Any]] = []
    new_labels: set[str] = set()

    if not args.skip_4:
        # Phase 1: 4 original profiles
        recs_4, dss_4, wall_4 = run_workload("4_original", REF_WORKERS_SQL, args.java_mem)
        all_runs.extend(recs_4)
        summaries.append(summarize_workload("4_original", recs_4, wall_4))
        new_labels.add("4_original")

        concordance = verify_original_4_concordance(dss_4)
        print("\n" + "=" * 78)
        print("  PHASE 1 — CONCORDANCE CHECK ON 4 ORIGINAL PROFILES (1-BY-1 vs MONOLITHIC)")
        print("=" * 78)
        print(f"  Pairs checked     : {concordance['pairs_checked']}/144")
        print(f"  Suitability match : {concordance['suit_matches']}/144")
        print(f"  Max GCS diff      : {concordance['max_gcs_diff']:.6f}")
        print(f"  Max AISA diff     : {concordance['max_aisa_diff']:.6f}")
        print(f"  Saved agreement   : {concordance['csv_path']}")
        print("=" * 78, flush=True)

        assert concordance["suit_matches"] == 144, "Suitability mismatch in isolated 4-worker check!"
        assert concordance["max_gcs_diff"] <= 1e-6, "GCS diff exceeded tolerance!"
        assert concordance["max_aisa_diff"] <= 1e-6, "AISA diff exceeded tolerance!"

    # Phase 2: Extended workloads beyond 31 workers
    for n in args.extend_sizes:
        sql_path = DATA_DIR / f"workers_{n}.sql"
        if not sql_path.exists():
            print(f"[WARN] Skipping N={n}: {sql_path} not found.")
            continue
        label = f"N_{n}"
        recs_n, _, wall_n = run_workload(label, sql_path, args.java_mem)
        all_runs.extend(recs_n)
        summaries.append(summarize_workload(label, recs_n, wall_n))
        new_labels.add(label)

    if args.merge_existing and runs_csv.exists() and summary_csv.exists():
        with open(runs_csv, "r", encoding="utf-8") as f:
            prev_runs = [r for r in csv.DictReader(f) if r["workload"] not in new_labels]
        with open(summary_csv, "r", encoding="utf-8") as f:
            prev_summaries = [r for r in csv.DictReader(f) if r["workload"] not in new_labels]
        all_runs = prev_runs + all_runs
        summaries = prev_summaries + summaries

        def _workload_sort_key(w: str) -> tuple[int, int, str]:
            if w == "4_original":
                return (0, 4, w)
            if w.startswith("N_") and w[2:].isdigit():
                return (1, int(w[2:]), w)
            return (2, 0, w)

        all_runs.sort(key=lambda r: (_workload_sort_key(str(r["workload"])), int(r["worker_index"])))
        summaries.sort(key=lambda s: _workload_sort_key(str(s["workload"])))

    with open(runs_csv, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(all_runs[0].keys()))
        writer.writeheader()
        writer.writerows(all_runs)

    with open(summary_csv, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(summaries[0].keys()))
        writer.writeheader()
        writer.writerows(summaries)

    config_json = RESULTS_DIR / "rq2_isolated_config.json"
    failures = [r for r in all_runs if r["status"] != "SUCCESS"]
    config_payload = {
        "experiment": "rq2_isolated_per_worker",
        "timestamp_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "environment": {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "rdflib": importlib.metadata.version("rdflib"),
            "owlready2": importlib.metadata.version("owlready2"),
            "morph_kgc": importlib.metadata.version("morph-kgc"),
        },
        "configuration": {
            "base_ontology": str(CLEAN_BASE_RDF.relative_to(PROJECT_ROOT)),
            "mapping_file": str(MAPPING_PATH.relative_to(PROJECT_ROOT)),
            "pellet_java_memory_mb": int(os.environ.get("PELLET_JAVA_MEMORY", str(args.java_mem))),
            "infer_property_values": True,
            "infer_data_property_values": True,
            "workloads_executed": [s["workload"] for s in summaries],
            "isolated_world_per_worker": True,
            "set_is_selected_true_per_worker": True,
        },
        "timings_summary_by_workload": summaries,
        "failures_count": len(failures),
        "failures": failures,
        "status": "SUCCESS" if not failures else "COMPLETED_WITH_FAILURES",
    }
    config_json.write_text(json.dumps(config_payload, indent=2), encoding="utf-8")

    print(f"\n✓ Saved per-worker runs to : {runs_csv}")
    print(f"✓ Saved workload summary to : {summary_csv}")
    print(f"✓ Saved config & timings to : {config_json}\n")


if __name__ == "__main__":
    main()
