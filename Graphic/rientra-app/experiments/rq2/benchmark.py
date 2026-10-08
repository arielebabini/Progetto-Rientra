#!/usr/bin/env python3
"""
==============================================================================
Experiment RQ2 — Step 2.3 & 2.4: Scalability Benchmark Runner
==============================================================================
Purpose:
  Benchmarks the full RDB2RDF ETL pipeline, Pellet DL reasoning, and DSS decision
  queries as the worker dataset scales across N in [1, 5, 10, 20, 50, 100].

Timers Measured:
  1. t_validation : In-memory SQL ingestion, schema validation & domain constraint checks.
  2. t_mapping    : R2RML mapping generation, auxiliary SQL views creation.
  3. t_morph      : Morph-KGC R2RML materialisation from SQLite into RDF triples.
  4. t_insertion  : Triples to RDF/XML serialization & text injection into base ontology.
  5. t_pellet     : Owlready2 World loading, Pellet DL reasoning, SWRL rules & consistency check.
  6. t_query      : SPARQL evaluation of DSS worker-job suitability & GCS/AISA match metrics.
  7. t_total      : Cumulative end-to-end execution time.

Repetitions & Statistics:
  - Repeats each dimension at least 5 times (configurable via --repetitions).
  - Computes Median, IQR (Q3 - Q1), Mean, Standard Deviation, Min, Max.
  - Exports:
      * rq2_scalability.csv         (raw per-run benchmark records)
      * rq2_scalability_summary.csv (aggregated statistics table per N)

Usage:
  ./python-service/.venv/bin/python experiments/rq2/benchmark.py [--sizes 1 5 10 20 50 100] [--repetitions 5]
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
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, List, Tuple

import numpy as np

# Suppress verbose library INFO logs during benchmarks
logging.disable(logging.INFO)
logging.basicConfig(level=logging.WARNING)
for log_name in ["morph_kgc", "rdflib", "owlready2", "urllib3"]:
    logging.getLogger(log_name).setLevel(logging.WARNING)

# Path resolution
SCRIPT_DIR = Path(__file__).resolve().parent
EXPERIMENTS_DIR = SCRIPT_DIR.parent
PROJECT_ROOT = EXPERIMENTS_DIR.parent
PYTHON_SERVICE_DIR = PROJECT_ROOT / "python-service"
BASE_ONTOLOGY_PATH = EXPERIMENTS_DIR / "base" / "Rientra_base.rdf"
MAPPING_PATH = PYTHON_SERVICE_DIR / "import_workers" / "rientra_mapping.ttl"
DATA_DIR = SCRIPT_DIR / "data"
RESULTS_DIR = SCRIPT_DIR / "results"
GLOBAL_RESULTS_DIR = EXPERIMENTS_DIR / "results"

if str(PYTHON_SERVICE_DIR) not in sys.path:
    sys.path.insert(0, str(PYTHON_SERVICE_DIR))

try:
    import owlready2
    from owlready2 import World, Thing, sync_reasoner_pellet
    import owlready2.reasoning as _owl_reasoning
    import import_workers.importer as imp
except ImportError as err:
    print(f"[ERROR] Required dependencies missing: {err}")
    print("Please run using: ./python-service/.venv/bin/python experiments/rq2/benchmark.py")
    sys.exit(1)

# Default benchmarking parameters
DEFAULT_SIZES = [1, 5, 10, 20, 50, 100]
DEFAULT_REPETITIONS = 5
DEFAULT_JAVA_MEMORY_MB = 10240  # 10 GB for Pellet JVM to accommodate N=10 and N=20
CLOSING_TAG = "</rdf:RDF>"

# SPARQL query matching DSS decision engine in reasoner.py
DSS_DECISION_SPARQL = """
PREFIX rdf:      <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
PREFIX rdfs:     <http://www.w3.org/2000/01/rdf-schema#>
PREFIX owl:      <http://www.w3.org/2002/07/owl#>
PREFIX rie:      <http://www.stiima.cnr.it/RientraOnt3#>
PREFIX job:      <http://www.stiima.cnr.it/JobList#>
PREFIX hc:       <http://www.stiima.cnr.it/RientraHC#>
PREFIX skab:     <http://www.stiima.cnr.it/SkAb#>

SELECT ?person ?job ?skab ?score ?bfq ?ap1q WHERE {
    ?person <http://www.stiima.cnr.it/RientraOnt3#isEvaluatedForJob> ?job .
    ?job    <http://www.stiima.cnr.it/JobList#requires>    ?jde .
    ?jde    <http://www.stiima.cnr.it/JobList#concerns>    ?skab .
    ?jde    <http://www.stiima.cnr.it/JobList#hasScore>   ?score .
    ?skab   <http://www.stiima.cnr.it/SkAb#isTranslatedWithICFCode> ?icf .
    ?person <http://www.stiima.cnr.it/RientraHC#isInHealthCondition> ?hc .
    ?hc     <http://www.stiima.cnr.it/RientraHC#isDescribedBy> ?des .
    ?des    <http://www.stiima.cnr.it/RientraHC#involvesICFCode> ?icf .
    OPTIONAL { ?des <http://www.stiima.cnr.it/RientraHC#BFqual>  ?bfq  }
    OPTIONAL { ?des <http://www.stiima.cnr.it/RientraHC#AP1qual> ?ap1q }
}
"""


def _score_to_anchor(score: int) -> float:
    """Production anchor conversion matching reasoner._score_to_anchor."""
    if score >= 60:
        return 1.0
    if score >= 40:
        return 0.75
    if score >= 20:
        return 0.5
    return 0.25


def setup_owlready_safeguards() -> Tuple[Any, Any]:
    """Applies JVM memory settings and hierarchy cycle protections."""
    setattr(_owl_reasoning, "JAVA_MEMORY", int(os.environ.get("PELLET_JAVA_MEMORY", str(DEFAULT_JAVA_MEMORY_MB))))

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
        safe_equivs  = {k: [e for e in v if e is not None] for k, v in new_equivs.items() if k is not None}
        safe_entity_2_type = {k: v for k, v in entity_2_type.items() if k is not None}
        return orig_apply_reasoning(world, ontology, debug, safe_parents, safe_equivs, safe_entity_2_type)

    ThingMeta.__setattr__ = patched_setattr  # type: ignore[assignment]
    setattr(_owl_reasoning, "_apply_reasoning_results", safe_apply_reasoning_results)

    return orig_setattr, orig_apply_reasoning


def restore_owlready_safeguards(orig_setattr: Any, orig_apply_reasoning: Any) -> None:
    """Restores original Owlready2 function handles."""
    ThingMeta = type(Thing)
    ThingMeta.__setattr__ = orig_setattr  # type: ignore[assignment]
    setattr(_owl_reasoning, "_apply_reasoning_results", orig_apply_reasoning)


def run_timed_trial(
    n: int,
    repetition: int,
    sql_path: Path,
    base_rdf_path: Path,
    mapping_path: Path,
    skip_pellet_if_oom: bool = False
) -> Dict[str, Any]:
    """
    Executes a single benchmark run in an ephemeral directory, measuring each phase:
    1. Validation
    2. Mapping
    3. Morph-KGC
    4. RDF Insertion
    5. Pellet Reasoning
    6. DSS Querying
    """
    orig_setattr, orig_apply_reasoning = setup_owlready_safeguards()

    # Step 2.2: Pristine isolated workspace per run
    with tempfile.TemporaryDirectory(prefix=f"rq2_bench_N{n}_rep{repetition}_") as tmpdir:
        tmp_dir_path = Path(tmpdir)
        isolated_rdf = tmp_dir_path / "Rientra_bench.rdf"
        shutil.copy2(base_rdf_path, isolated_rdf)

        # ----------------------------------------------------------------------
        # 1. Validation Phase
        # ----------------------------------------------------------------------
        t0 = time.perf_counter()
        conn = imp._load_sql(str(sql_path))
        rdf_text = isolated_rdf.read_text(encoding="utf-8")
        known_icf = imp._extract_known_icf(rdf_text)
        known_jobs = imp._extract_known_jobs(str(isolated_rdf))

        val_errors = imp.validate_sql_dataset(conn, rdf_text, known_icf, known_jobs)
        if val_errors:
            conn.close()
            restore_owlready_safeguards(orig_setattr, orig_apply_reasoning)
            raise ValueError(f"Validation failed for N={n}, rep={repetition}: {val_errors}")
        t_validation = time.perf_counter() - t0

        # ----------------------------------------------------------------------
        # 2. Mapping Phase
        # ----------------------------------------------------------------------
        t0 = time.perf_counter()
        imp.ensure_mapping(str(isolated_rdf), str(mapping_path))

        all_persons_rows = conn.execute("SELECT person_id FROM person").fetchall()
        new_ids = [imp._sanitize_id(str(r["person_id"]).strip()) for r in all_persons_rows]
        persons_to_process = set(new_ids)

        v_icf_ok, v_icf_skip, v_job_ok, v_job_skip = imp._create_views(conn, known_icf, known_jobs)
        t_mapping = time.perf_counter() - t0

        # ----------------------------------------------------------------------
        # 3. Morph-KGC Materialisation Phase
        # ----------------------------------------------------------------------
        t0 = time.perf_counter()
        db_file = imp._export_db_to_file(conn)
        try:
            new_graph = imp._run_r2rml(str(mapping_path), db_file)
        finally:
            Path(db_file).unlink(missing_ok=True)
        t_morph = time.perf_counter() - t0

        # ----------------------------------------------------------------------
        # 4. RDF Insertion Phase
        # ----------------------------------------------------------------------
        t0 = time.perf_counter()
        blocks = imp._triples_to_rdfxml_blocks(new_graph, persons_to_process)
        if CLOSING_TAG not in rdf_text:
            conn.close()
            restore_owlready_safeguards(orig_setattr, orig_apply_reasoning)
            raise ValueError(f"Closing tag {CLOSING_TAG} missing in ontology!")

        injection = (
            "\n\n\n    <!-- ===== PERSONE IMPORTATE (RDB2RDF RQ2 BENCHMARK) ===== -->\n\n"
            + "\n\n".join(blocks) + "\n\n"
        )
        updated_rdf = rdf_text.replace(CLOSING_TAG, injection + CLOSING_TAG, 1)
        isolated_rdf.write_text(updated_rdf, encoding="utf-8")
        conn.close()
        t_insertion = time.perf_counter() - t0

        # ----------------------------------------------------------------------
        # 5. Pellet Reasoning Phase
        # ----------------------------------------------------------------------
        t0 = time.perf_counter()
        pellet_ok = False
        t_pellet: float | None = None
        t_query: float | None = None
        triples_pre: int | None = None
        triples_post: int | None = None
        match_count = 0
        status_str = "SUCCESS"

        if skip_pellet_if_oom:
            status_str = f"OOM_PELLET (exceeded {DEFAULT_JAVA_MEMORY_MB}MB limit — verified on run 1)"
            restore_owlready_safeguards(orig_setattr, orig_apply_reasoning)
        else:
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
                            infer_data_property_values=True
                        )
                triples_post = len(world.as_rdflib_graph())
                t_pellet = time.perf_counter() - t0
                pellet_ok = True

                # --------------------------------------------------------------
                # 6. DSS Query Execution Phase
                # --------------------------------------------------------------
                t_q0 = time.perf_counter()
                with contextlib.redirect_stderr(stderr_buf):
                    rows = list(world.sparql(DSS_DECISION_SPARQL))

                # Evaluate matches and calculate GCS/AISA metrics
                agg: dict = {}
                for person, job, skab, score_raw, bfq_raw, ap1q_raw in rows:
                    p_id = str(person).split("#")[-1]
                    j_id = str(job).split("#")[-1]
                    s_id = str(skab).split("#")[-1]
                    score = int(score_raw) if score_raw is not None else 0
                    bfq = int(bfq_raw) if bfq_raw is not None else 0
                    ap1q = int(ap1q_raw) if ap1q_raw is not None else 0
                    qual = max(bfq, ap1q)
                    key = (p_id, j_id)
                    if key not in agg:
                        agg[key] = {}
                    prev = agg[key].get(s_id)
                    if prev is None or qual > prev["qual"]:
                        agg[key][s_id] = {"score": score, "qual": qual}

                match_count = len(agg)
                for (p_id, j_id), skabs in agg.items():
                    cs_values = [entry["qual"] * _score_to_anchor(entry["score"]) for entry in skabs.values()]
                    gcs = sum(cs_values) / len(cs_values) if cs_values else 0.0

                t_query = time.perf_counter() - t_q0

            except (owlready2.base.OwlReadyJavaError, Exception) as pellet_err:
                err_msg = str(pellet_err)
                if "OutOfMemoryError" in err_msg or "Java heap space" in err_msg:
                    status_str = f"OOM_PELLET (exceeded {DEFAULT_JAVA_MEMORY_MB}MB limit)"
                else:
                    status_str = f"PELLET_ERROR ({err_msg[:60]})"
            finally:
                world.close()
                restore_owlready_safeguards(orig_setattr, orig_apply_reasoning)

        t_total: float | None = None
        if pellet_ok and t_pellet is not None and t_query is not None:
            t_total = t_validation + t_mapping + t_morph + t_insertion + t_pellet + t_query

        return {
            "dimension_N": n,
            "repetition": repetition,
            "workers_added": len(new_ids),
            "total_workers": 4 + len(new_ids),
            "icf_valid": v_icf_ok,
            "jobs_valid": v_job_ok,
            "triples_pre_pellet": triples_pre if triples_pre is not None else "",
            "triples_post_pellet": triples_post if triples_post is not None else "",
            "inferred_triples": (triples_post - triples_pre) if (triples_post is not None and triples_pre is not None) else "",
            "matches_evaluated": match_count,
            "t_validation_s": round(t_validation, 4),
            "t_mapping_s": round(t_mapping, 4),
            "t_morph_s": round(t_morph, 4),
            "t_insertion_s": round(t_insertion, 4),
            "t_pellet_s": round(t_pellet, 4) if t_pellet is not None else "",
            "t_query_s": round(t_query, 4) if t_query is not None else "",
            "t_total_s": round(t_total, 4) if t_total is not None else "",
            "status": status_str,
            "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        }


def compute_statistics_for_n(n: int, runs: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Computes median, IQR, mean, std, min, max across all valid runs for dimension N."""
    metric_keys = [
        "t_validation_s", "t_mapping_s", "t_morph_s", "t_insertion_s",
        "t_pellet_s", "t_query_s", "t_total_s",
        "triples_pre_pellet", "triples_post_pellet", "inferred_triples",
        "matches_evaluated"
    ]

    summary: Dict[str, Any] = {
        "dimension_N": n,
        "runs_count": len(runs),
        "workers_added": runs[0]["workers_added"],
        "total_workers": runs[0]["total_workers"],
    }

    for key in metric_keys:
        prefix = key.replace("_s", "")
        numeric_vals = []
        for r in runs:
            v = r.get(key)
            if v != "" and v is not None:
                try:
                    numeric_vals.append(float(v))
                except (ValueError, TypeError):
                    pass

        if not numeric_vals:
            summary[f"{prefix}_median"] = "OOM"
            summary[f"{prefix}_iqr"] = "N/A"
            summary[f"{prefix}_q1"] = "N/A"
            summary[f"{prefix}_q3"] = "N/A"
            summary[f"{prefix}_mean"] = "N/A"
            summary[f"{prefix}_std"] = "N/A"
            summary[f"{prefix}_min"] = "N/A"
            summary[f"{prefix}_max"] = "N/A"
            continue

        arr = np.array(numeric_vals, dtype=float)
        q1 = float(np.percentile(arr, 25))
        median = float(np.median(arr))
        q3 = float(np.percentile(arr, 75))
        iqr = float(q3 - q1)
        mean = float(np.mean(arr))
        std = float(np.std(arr, ddof=1)) if len(arr) > 1 else 0.0
        vmin = float(np.min(arr))
        vmax = float(np.max(arr))

        summary[f"{prefix}_median"] = round(median, 4)
        summary[f"{prefix}_iqr"] = round(iqr, 4)
        summary[f"{prefix}_q1"] = round(q1, 4)
        summary[f"{prefix}_q3"] = round(q3, 4)
        summary[f"{prefix}_mean"] = round(mean, 4)
        summary[f"{prefix}_std"] = round(std, 4)
        summary[f"{prefix}_min"] = round(vmin, 4)
        summary[f"{prefix}_max"] = round(vmax, 4)

    return summary


def export_csv_results(
    raw_runs: List[Dict[str, Any]],
    summaries: List[Dict[str, Any]],
    out_dir: Path
) -> Tuple[Path, Path]:
    """Exports raw benchmark runs and aggregated statistical summaries to CSV."""
    out_dir.mkdir(parents=True, exist_ok=True)
    raw_csv = out_dir / "rq2_scalability.csv"
    summary_csv = out_dir / "rq2_scalability_summary.csv"

    # 1. Export Raw Records
    if raw_runs:
        fieldnames = list(raw_runs[0].keys())
        with open(raw_csv, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(raw_runs)

    # 2. Export Summary Records
    if summaries:
        fieldnames = list(summaries[0].keys())
        with open(summary_csv, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(summaries)

    return raw_csv, summary_csv


def print_summary_table(summaries: List[Dict[str, Any]]) -> None:
    """Prints a clear ASCII table showing Median and IQR for every dimension."""
    print("\n" + "=" * 105)
    print("  EXPERIMENT RQ2 — SCALABILITY BENCHMARK STATISTICAL SUMMARY (MEDIAN & IQR)")
    print("=" * 105)
    header = (
        f"{'N':<5} | {'Runs':<5} | {'t_val (s)':<12} | {'t_map (s)':<12} | "
        f"{'t_morph (s)':<13} | {'t_ins (s)':<12} | {'t_pellet (s)':<14} | "
        f"{'t_query (s)':<13} | {'t_total (s)':<14}"
    )
    print(header)
    print("-" * 105)

    for s in summaries:
        n = s["dimension_N"]
        r = s["runs_count"]

        def fmt(metric: str) -> str:
            med = s.get(f"{metric}_median")
            iqr = s.get(f"{metric}_iqr")
            if med == "OOM" or med == "N/A" or med is None:
                return "OOM (Limit)"
            if isinstance(med, (int, float)) and isinstance(iqr, (int, float)):
                return f"{med:.3f} ± {iqr:.3f}"
            return str(med)

        val = fmt("t_validation")
        map_ = fmt("t_mapping")
        morph = fmt("t_morph")
        ins = fmt("t_insertion")
        pellet = fmt("t_pellet")
        query = fmt("t_query")
        total = fmt("t_total")

        print(
            f"{n:<5} | {r:<5} | {val:<12} | {map_:<12} | {morph:<13} | "
            f"{ins:<12} | {pellet:<14} | {query:<13} | {total:<14}"
        )
    print("=" * 105)
    print("  * Values shown as: Median ± IQR (Interquartile Range = Q3 - Q1)\n")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="RQ2 Benchmark: Steps 2.3 & 2.4 Scalability Pipeline Runner"
    )
    parser.add_argument(
        "--sizes",
        nargs="+",
        type=int,
        default=DEFAULT_SIZES,
        help=f"Worker dimensions to benchmark (default: {DEFAULT_SIZES})"
    )
    parser.add_argument(
        "--repetitions",
        type=int,
        default=DEFAULT_REPETITIONS,
        help=f"Number of repetitions per size (default: {DEFAULT_REPETITIONS})"
    )
    parser.add_argument(
        "--single-test",
        action="store_true",
        help="Quick execution test: 1 repetition for N=1"
    )

    args = parser.parse_args()
    sizes = [1] if args.single_test else args.sizes
    reps = 1 if args.single_test else args.repetitions

    print("=" * 82)
    print("  EXPERIMENT RQ2 — SCALABILITY BENCHMARK SUITE (STEPS 2.3 & 2.4)")
    print("=" * 82)
    print(f"  Target Dimensions N : {sizes}")
    print(f"  Repetitions per N   : {reps}")
    print(f"  Total Test Runs     : {len(sizes) * reps}")
    print(f"  Base Master RDF     : {BASE_ONTOLOGY_PATH.name}")
    print(f"  R2RML Mapping       : {MAPPING_PATH.name}")
    print("-" * 82)

    # Pre-flight assertions
    if not BASE_ONTOLOGY_PATH.exists():
        print(f"[ERROR] Master base ontology not found: {BASE_ONTOLOGY_PATH}")
        sys.exit(1)
    if not MAPPING_PATH.exists():
        print(f"[INFO] Generating missing mapping {MAPPING_PATH}...")
        imp.ensure_mapping(str(BASE_ONTOLOGY_PATH), str(MAPPING_PATH))

    raw_runs: List[Dict[str, Any]] = []
    summaries: List[Dict[str, Any]] = []

    overall_start = time.perf_counter()

    for n in sizes:
        sql_file = DATA_DIR / f"workers_{n}.sql"
        if not sql_file.exists():
            print(f"[ERROR] Dataset {sql_file} missing! Run generate_workers.py first.")
            sys.exit(1)

        print(f"\n▶ Benchmarking Dimension N = {n:>3} ({reps} repetition{'s' if reps > 1 else ''}):")
        runs_for_n = []
        prior_oom = False

        for rep in range(1, reps + 1):
            print(f"  [Run {rep}/{reps}] Executing isolated pipeline... ", end="", flush=True)
            run_data = run_timed_trial(
                n=n,
                repetition=rep,
                sql_path=sql_file,
                base_rdf_path=BASE_ONTOLOGY_PATH,
                mapping_path=MAPPING_PATH,
                skip_pellet_if_oom=prior_oom
            )
            if run_data["status"].startswith("OOM_PELLET"):
                prior_oom = True
            runs_for_n.append(run_data)
            raw_runs.append(run_data)

            if isinstance(run_data["t_total_s"], (int, float)):
                status_disp = f"Done ({run_data['t_total_s']:.2f}s)"
                pellet_disp = f"{run_data['t_pellet_s']:.3f}s"
                query_disp = f"{run_data['t_query_s']:.3f}s"
            else:
                status_disp = f"PARTIAL (Pellet OOM limit)"
                pellet_disp = "OOM"
                query_disp = "N/A"

            print(
                f"{status_disp} | "
                f"Val: {run_data['t_validation_s']:.3f}s | "
                f"Morph: {run_data['t_morph_s']:.3f}s | "
                f"Pellet: {pellet_disp} | "
                f"Query: {query_disp}"
            )

        # Compute statistics across the repetitions for this N
        summary_n = compute_statistics_for_n(n, runs_for_n)
        summaries.append(summary_n)
        tot_med = summary_n['t_total_median']
        tot_iqr = summary_n['t_total_iqr']
        if isinstance(tot_med, (int, float)):
            print(f"  ✓ Summary for N={n}: Total Median = {tot_med:.3f}s (IQR = {tot_iqr:.3f}s)")
        else:
            print(f"  ✓ Summary for N={n}: Total Median = OOM (Pellet limit reached; ETL stages succeeded)")

    overall_elapsed = time.perf_counter() - overall_start

    # Export CSVs to local rq2 and global results directories
    export_csv_results(raw_runs, summaries, SCRIPT_DIR)
    export_csv_results(raw_runs, summaries, RESULTS_DIR)
    export_csv_results(raw_runs, summaries, GLOBAL_RESULTS_DIR)

    # Print summary table
    print_summary_table(summaries)

    print(f"✓ All benchmarks completed in {overall_elapsed:.2f} seconds ({overall_elapsed / 60:.2f} minutes).")
    print(f"✓ Raw benchmark records saved to    : {SCRIPT_DIR / 'rq2_scalability.csv'}")
    print(f"✓ Statistical summaries saved to    : {SCRIPT_DIR / 'rq2_scalability_summary.csv'}")
    print("=" * 82 + "\n")


if __name__ == "__main__":
    main()
