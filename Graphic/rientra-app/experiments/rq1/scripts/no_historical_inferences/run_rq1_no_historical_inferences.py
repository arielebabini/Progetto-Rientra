#!/usr/bin/env python3
"""
==============================================================================
Experiment RQ1 (Clean Baseline): Comparison Without Historical Inferences
==============================================================================
Purpose:
  Repeats the RQ1 validation protocol after stripping all historical
  materialized SWRL inferences (is*ImportantFor, hasSpecificCriticality,
  matchedJob) from both the clean base ontology and the reference source
  ontology before ETL and Pellet reasoning.

Outputs:
  - Ontologies (in experiments/rq1/ontologies/no_historical_inferences/):
      * Rientra_base_no_reference_no_hist.rdf
      * reference_source_no_hist.rdf
      * Rientra_etl_no_hist.rdf
      * reference_reasoned_no_hist.rdf
      * etl_reasoned_no_hist.rdf
  - Results (in experiments/rq1/results/no_historical_inferences/):
      * rq1_no_hist_counts.csv
      * rq1_no_hist_asserted_results.csv
      * rq1_no_hist_inference_results.csv
      * rq1_no_hist_dss_results.csv
==============================================================================
"""

from __future__ import annotations

import csv
import datetime
import importlib.metadata
import json
import os
import platform
import re
import shutil
import sys
import time
from pathlib import Path
from typing import Any

import rdflib

SCRIPT_DIR = Path(__file__).resolve().parent
RQ1_SCRIPTS_DIR = SCRIPT_DIR.parent
RQ1_DIR = RQ1_SCRIPTS_DIR.parent
PROJECT_ROOT = RQ1_DIR.parent.parent
PYTHON_SERVICE_DIR = PROJECT_ROOT / "python-service"

for p in (str(RQ1_SCRIPTS_DIR), str(PYTHON_SERVICE_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from import_workers.importer import ensure_mapping, import_sql_dataset
import compare_asserted
import compare_dss
import reasoner
import run_rq1_reasoning

ONTOLOGIES_DIR = RQ1_DIR / "ontologies"
CLEAN_ONTOLOGIES_DIR = ONTOLOGIES_DIR / "no_historical_inferences"
CLEAN_ONTOLOGIES_DIR.mkdir(parents=True, exist_ok=True)
DATA_DIR = RQ1_DIR / "data"
ORIG_RESULTS_DIR = RQ1_DIR / "results"
RESULTS_DIR = ORIG_RESULTS_DIR / "no_historical_inferences"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)

ORIG_BASE = ONTOLOGIES_DIR / "Rientra_base_no_reference.rdf"
ORIG_REF_SRC = ONTOLOGIES_DIR / "reference_source.rdf"
ORIG_ETL_SRC = ONTOLOGIES_DIR / "Rientra_etl.rdf"
ORIG_REF_REA = ONTOLOGIES_DIR / "reference_reasoned.rdf"
ORIG_ETL_REA = ONTOLOGIES_DIR / "etl_reasoned.rdf"
ORIG_DSS_CSV = ORIG_RESULTS_DIR / "rq1_dss_results.csv"

CLEAN_BASE = CLEAN_ONTOLOGIES_DIR / "Rientra_base_no_reference_no_hist.rdf"
CLEAN_REF_SRC = CLEAN_ONTOLOGIES_DIR / "reference_source_no_hist.rdf"
CLEAN_ETL_SRC = CLEAN_ONTOLOGIES_DIR / "Rientra_etl_no_hist.rdf"
CLEAN_REF_REA = CLEAN_ONTOLOGIES_DIR / "reference_reasoned_no_hist.rdf"
CLEAN_ETL_REA = CLEAN_ONTOLOGIES_DIR / "etl_reasoned_no_hist.rdf"

SQL_INPUT = DATA_DIR / "reference_workers.sql"
TARGETS_JSON = DATA_DIR / "inference_targets.json"
MAPPING_FILE = PYTHON_SERVICE_DIR / "import_workers" / "rientra_mapping.ttl"

COUNTS_CSV = RESULTS_DIR / "rq1_no_hist_counts.csv"
ASSERTED_CSV = RESULTS_DIR / "rq1_no_hist_asserted_results.csv"
INFERENCE_CSV = RESULTS_DIR / "rq1_no_hist_inference_results.csv"
DSS_CSV = RESULTS_DIR / "rq1_no_hist_dss_results.csv"
CONFIG_JSON = RESULTS_DIR / "rq1_no_hist_config.json"

HISTORICAL_INF_PATTERN = re.compile(
    r"^\s*<Rien:matchedJob\b[^>]*/?>\s*\n"
    r"|^\s*<Rien:hasSpecificCriticality\b[^>]*>.*?</Rien:hasSpecificCriticality>\s*\n",
    re.MULTILINE,
)

HISTORICAL_PREDICATE_NAMES = {"hasSpecificCriticality", "matchedJob"}

JOB_CLASS = rdflib.URIRef("http://www.stiima.cnr.it/JobList#Job")
HC_CLASS = rdflib.URIRef("http://www.stiima.cnr.it/RientraHC#Health_Condition")


def strip_historical_inferences(src_path: Path, dst_path: Path, target_props: list[dict[str, Any]]) -> int:
    """Strip historical worker-evaluation SWRL assertions (hasSpecificCriticality, matchedJob)
    while keeping static job-importance relations, TBox, SWRL rules, and prefixes intact."""
    raw = src_path.read_text(encoding="utf-8")
    cleaned, removed_lines = HISTORICAL_INF_PATTERN.subn("", raw)
    dst_path.write_text(cleaned, encoding="utf-8")

    g = rdflib.Graph().parse(str(dst_path), format="xml")
    for prop in target_props:
        if prop["property_name"] in HISTORICAL_PREDICATE_NAMES:
            rem = len(list(g.triples((None, rdflib.URIRef(prop["uri"]), None))))
            assert rem == 0, f"{dst_path.name} still has {rem} triples for {prop['property_name']}"
    return removed_lines


def measure_graph_counts(path: Path, label: str, stage: str, target_props: list[dict[str, Any]]) -> dict[str, Any]:
    """Count total triples, inferred properties, and asserted remainder on an RDF graph."""
    g = rdflib.Graph().parse(str(path), format="xml")
    total_triples = len(g)
    prop_counts: dict[str, int] = {}
    inferred_sum = 0
    for prop in target_props:
        cnt = len(list(g.triples((None, rdflib.URIRef(prop["uri"]), None))))
        prop_counts[prop["property_name"]] = cnt
        inferred_sum += cnt

    return {
        "variant": label,
        "stage": stage,
        "file": path.name,
        "total_triples": total_triples,
        "non_swrl_asserted_triples": total_triples - inferred_sum,
        "swrl_inferred_total": inferred_sum,
        "isVeryImportantFor": prop_counts.get("isVeryImportantFor", 0),
        "isImportantFor": prop_counts.get("isImportantFor", 0),
        "isSomewhatImportantFor": prop_counts.get("isSomewhatImportantFor", 0),
        "isLessImportantFor": prop_counts.get("isLessImportantFor", 0),
        "hasSpecificCriticality": prop_counts.get("hasSpecificCriticality", 0),
        "matchedJob": prop_counts.get("matchedJob", 0),
        "job_subsumption_count": len(set(g.subjects(rdflib.RDF.type, JOB_CLASS))),
        "hc_subsumption_count": len(set(g.subjects(rdflib.RDF.type, HC_CLASS))),
    }


def run_asserted_comparison(ref_path: Path, etl_path: Path) -> None:
    """Run asserted profile comparison (Ref vs ETL) without historical inferences."""
    g_ref = rdflib.Graph().parse(str(ref_path), format="xml")
    g_etl = rdflib.Graph().parse(str(etl_path), format="xml")
    workers = ["FrancaNeri", "MarcoRossi", "PaoloBianchi", "SandraVerdi"]
    rows: list[dict[str, Any]] = []
    tot_tp = tot_fp = tot_fn = 0
    total_ref_jobs = total_etl_jobs = 0
    total_ref_icf = total_etl_icf = 0
    all_jobs_match = all_icf_match = all_exact_match = True

    for pid in workers:
        r_prof = compare_asserted.extract_worker_profile(g_ref, pid)
        e_prof = compare_asserted.extract_worker_profile(g_etl, pid)

        name_match = (
            r_prof["first_name"] == e_prof["first_name"]
            and r_prof["surname"] == e_prof["surname"]
        )
        r_jobs, e_jobs = r_prof["jobs"], e_prof["jobs"]
        jobs_tp = len(r_jobs & e_jobs)
        jobs_fp = len(e_jobs - r_jobs)
        jobs_fn = len(r_jobs - e_jobs)

        r_icfs, e_icfs = r_prof["icfs"], e_prof["icfs"]
        icf_tp = sum(1 for c, q in r_icfs.items() if c in e_icfs and e_icfs[c] == q)
        icf_fn = sum(1 for c, q in r_icfs.items() if c not in e_icfs or e_icfs[c] != q)
        icf_fp = sum(1 for c, q in e_icfs.items() if c not in r_icfs or r_icfs[c] != q)

        w_tp = (1 if name_match else 0) + jobs_tp + icf_tp
        w_fp = (0 if name_match else 1) + jobs_fp + icf_fp
        w_fn = (0 if name_match else 1) + jobs_fn + icf_fn
        p = w_tp / (w_tp + w_fp) if (w_tp + w_fp) else 0.0
        r = w_tp / (w_tp + w_fn) if (w_tp + w_fn) else 0.0
        f1 = (2 * p * r / (p + r)) if (p + r) else 0.0

        tot_tp += w_tp
        tot_fp += w_fp
        tot_fn += w_fn
        jobs_ok = (r_jobs == e_jobs)
        icfs_ok = (r_icfs == e_icfs)
        exact_ok = jobs_ok and icfs_ok
        total_ref_jobs += len(r_jobs)
        total_etl_jobs += len(e_jobs)
        total_ref_icf += len(r_icfs)
        total_etl_icf += len(e_icfs)
        all_jobs_match = all_jobs_match and jobs_ok
        all_icf_match = all_icf_match and icfs_ok
        all_exact_match = all_exact_match and exact_ok

        rows.append({
            "worker_id": pid,
            "full_name": f"{r_prof['first_name']} {r_prof['surname']}",
            "ref_jobs_count": len(r_jobs),
            "etl_jobs_count": len(e_jobs),
            "jobs_match": jobs_ok,
            "ref_icf_count": len(r_icfs),
            "etl_icf_count": len(e_icfs),
            "icf_match": icfs_ok,
            "exact_match": exact_ok,
            "tp": w_tp,
            "fp": w_fp,
            "fn": w_fn,
            "precision": f"{p:.4f}",
            "recall": f"{r:.4f}",
            "f1_score": f"{f1:.4f}",
        })

    g_p = tot_tp / (tot_tp + tot_fp) if (tot_tp + tot_fp) else 0.0
    g_r = tot_tp / (tot_tp + tot_fn) if (tot_tp + tot_fn) else 0.0
    g_f1 = (2 * g_p * g_r / (g_p + g_r)) if (g_p + g_r) else 0.0
    rows.append({
        "worker_id": "GLOBAL_TOTAL",
        "full_name": "ALL 4 BENCHMARK WORKERS",
        "ref_jobs_count": total_ref_jobs,
        "etl_jobs_count": total_etl_jobs,
        "jobs_match": all_jobs_match,
        "ref_icf_count": total_ref_icf,
        "etl_icf_count": total_etl_icf,
        "icf_match": all_icf_match,
        "exact_match": all_exact_match,
        "tp": tot_tp,
        "fp": tot_fp,
        "fn": tot_fn,
        "precision": f"{g_p:.4f}",
        "recall": f"{g_r:.4f}",
        "f1_score": f"{g_f1:.4f}",
    })

    with open(ASSERTED_CSV, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def run_inference_comparison(ref_rea: Path, etl_rea: Path, target_props: list[dict[str, Any]]) -> None:
    """Compare inferred properties between clean-baseline reasoned Ref and ETL."""
    g_ref = rdflib.Graph().parse(str(ref_rea), format="xml")
    g_etl = rdflib.Graph().parse(str(etl_rea), format="xml")
    rows = []
    tot_ref = tot_etl = tot_common = 0

    for prop in target_props:
        p_uri = rdflib.URIRef(prop["uri"])
        ref_set = {(str(s), str(o)) for s, _, o in g_ref.triples((None, p_uri, None))}
        etl_set = {(str(s), str(o)) for s, _, o in g_etl.triples((None, p_uri, None))}
        common = ref_set & etl_set
        c_ref, c_etl, c_com = len(ref_set), len(etl_set), len(common)
        tot_ref += c_ref
        tot_etl += c_etl
        tot_common += c_com
        p = c_com / c_etl if c_etl else (1.0 if c_ref == 0 else 0.0)
        r = c_com / c_ref if c_ref else (1.0 if c_etl == 0 else 0.0)
        f1 = (2 * p * r / (p + r)) if (p + r) else 1.0
        agr = 100.0 if ref_set == etl_set else (c_com / max(c_ref, c_etl) * 100.0)
        rows.append({
            "property_name": prop["property_name"],
            "derivation_source": prop["derivation_source"],
            "ref_triples_count": c_ref,
            "etl_triples_count": c_etl,
            "common_triples_count": c_com,
            "ref_only_count": len(ref_set - etl_set),
            "etl_only_count": len(etl_set - ref_set),
            "precision": f"{p:.4f}",
            "recall": f"{r:.4f}",
            "f1_score": f"{f1:.4f}",
            "agreement_pct": f"{agr:.2f}%",
            "perfect_match": ref_set == etl_set,
        })

    op = tot_common / tot_etl if tot_etl else 1.0
    orr = tot_common / tot_ref if tot_ref else 1.0
    of1 = (2 * op * orr / (op + orr)) if (op + orr) else 1.0
    oagr = (tot_common / max(tot_ref, tot_etl) * 100.0) if max(tot_ref, tot_etl) else 100.0
    rows.append({
        "property_name": "GLOBAL_INFERENCES_TOTAL",
        "derivation_source": "SWRL_RULES_1_TO_13_AND_OWL_DL",
        "ref_triples_count": tot_ref,
        "etl_triples_count": tot_etl,
        "common_triples_count": tot_common,
        "ref_only_count": tot_ref - tot_common,
        "etl_only_count": tot_etl - tot_common,
        "precision": f"{op:.4f}",
        "recall": f"{orr:.4f}",
        "f1_score": f"{of1:.4f}",
        "agreement_pct": f"{oagr:.2f}%",
        "perfect_match": (tot_ref == tot_etl == tot_common),
    })

    with open(INFERENCE_CSV, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def run_dss_comparison(ref_rea: Path, etl_rea: Path) -> dict[str, Any]:
    """Compare all 144 worker-job evaluations and cross-check against original RQ1 DSS CSV."""
    g_ref = rdflib.Graph().parse(str(ref_rea), format="xml")
    g_etl = rdflib.Graph().parse(str(etl_rea), format="xml")

    hc_ref = compare_dss.extract_health_conditions(g_ref)
    hc_etl = compare_dss.extract_health_conditions(g_etl)
    assert hc_ref == hc_etl, "Health conditions mismatch between clean ref and clean ETL!"

    imp_ref = compare_dss.extract_job_importance(g_ref)
    imp_etl = compare_dss.extract_job_importance(g_etl)
    assert imp_ref == imp_etl, "Job importance mismatch between clean ref and clean ETL!"

    matches_ref = compare_dss.extract_dss_matches(g_ref)
    matches_etl = compare_dss.extract_dss_matches(g_etl)
    assert len(matches_ref) == 144 and len(matches_etl) == 144

    orig_by_key: dict[tuple[str, str], dict[str, str]] = {}
    with open(ORIG_DSS_CSV, "r", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            orig_by_key[(row["worker_id"], row["job_id"])] = row

    TOLERANCE = 1e-6
    rows = []
    max_gcs_err = 0.0
    max_aisa_err = 0.0
    max_orig_gcs_diff = 0.0
    max_orig_aisa_diff = 0.0
    suit_matches = 0
    detail_matches = 0
    orig_suit_matches = 0

    for key in sorted(matches_ref):
        wid, jid = key
        m_ref = matches_ref[key]
        m_etl = matches_etl[key]
        orig = orig_by_key[key]

        gcs_diff = abs(m_ref["gcs_pct"] - m_etl["gcs_pct"])
        aisa_diff = abs(m_ref["aisa_pct"] - m_etl["aisa_pct"])
        max_gcs_err = max(max_gcs_err, gcs_diff)
        max_aisa_err = max(max_aisa_err, aisa_diff)

        suit_match = m_ref["suitability"] == m_etl["suitability"]
        detail_match = m_ref["cs_by_skab"] == m_etl["cs_by_skab"]
        if suit_match:
            suit_matches += 1
        if detail_match:
            detail_matches += 1

        orig_gcs_diff = abs(round(m_etl["gcs_pct"], 4) - float(orig["etl_gcs_pct"]))
        orig_aisa_diff = abs(round(m_etl["aisa_pct"], 4) - float(orig["etl_aisa_pct"]))
        max_orig_gcs_diff = max(max_orig_gcs_diff, orig_gcs_diff)
        max_orig_aisa_diff = max(max_orig_aisa_diff, orig_aisa_diff)
        same_orig_suit = m_etl["suitability"] == orig["etl_suitability"]
        if same_orig_suit:
            orig_suit_matches += 1

        rows.append({
            "worker_id": wid,
            "job_id": jid,
            "ref_gcs_pct": f"{m_ref['gcs_pct']:.4f}",
            "etl_gcs_pct": f"{m_etl['gcs_pct']:.4f}",
            "gcs_diff": f"{gcs_diff:.10f}",
            "ref_aisa_pct": f"{m_ref['aisa_pct']:.4f}",
            "etl_aisa_pct": f"{m_etl['aisa_pct']:.4f}",
            "aisa_diff": f"{aisa_diff:.10f}",
            "ref_suitability": m_ref["suitability"],
            "etl_suitability": m_etl["suitability"],
            "suitability_match": suit_match,
            "skills_evaluated_count": m_ref["n_total"],
            "skill_criticalities_match": detail_match,
            "dss_outcome_agreement": (
                suit_match and detail_match and gcs_diff <= TOLERANCE and aisa_diff <= TOLERANCE
            ),
            "orig_etl_gcs_pct": orig["etl_gcs_pct"],
            "orig_etl_aisa_pct": orig["etl_aisa_pct"],
            "orig_etl_suitability": orig["etl_suitability"],
            "diff_vs_orig_gcs": f"{orig_gcs_diff:.6f}",
            "diff_vs_orig_aisa": f"{orig_aisa_diff:.6f}",
            "same_suitability_vs_orig": same_orig_suit,
        })

    with open(DSS_CSV, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    return {
        "pairs": len(rows),
        "max_gcs_err": max_gcs_err,
        "max_aisa_err": max_aisa_err,
        "suit_matches": suit_matches,
        "detail_matches": detail_matches,
        "max_orig_gcs_diff": max_orig_gcs_diff,
        "max_orig_aisa_diff": max_orig_aisa_diff,
        "orig_suit_matches": orig_suit_matches,
        "imp_counts": {k: len(v) for k, v in imp_etl.items()},
    }


def main() -> None:
    print("=" * 78)
    print("  RQ1 CLEAN BASELINE: VALIDATION WITHOUT HISTORICAL INFERENCES")
    print("=" * 78)

    t_overall0 = time.perf_counter()
    timings: dict[str, float] = {}
    errors: list[str] = []

    targets_data = json.loads(TARGETS_JSON.read_text(encoding="utf-8"))
    target_props = targets_data["inferred_properties"]

    try:
        # 1. Strip historical inferences from both baselines
        print("\n[1/6] Stripping historical inferences from baselines...")
        t0 = time.perf_counter()
        n_base = strip_historical_inferences(ORIG_BASE, CLEAN_BASE, target_props)
        n_ref = strip_historical_inferences(ORIG_REF_SRC, CLEAN_REF_SRC, target_props)
        timings["t_strip_s"] = round(time.perf_counter() - t0, 4)
        print(f"  ✓ Stripped {n_base} inference lines from {ORIG_BASE.name} -> {CLEAN_BASE.name}")
        print(f"  ✓ Stripped {n_ref} inference lines from {ORIG_REF_SRC.name} -> {CLEAN_REF_SRC.name}")

        # 2. Run production ETL on clean stripped base
        print("\n[2/6] Running production ETL on clean base without historical inferences...")
        t0 = time.perf_counter()
        shutil.copy2(CLEAN_BASE, CLEAN_ETL_SRC)
        ensure_mapping(str(CLEAN_BASE), str(MAPPING_FILE))
        res = import_sql_dataset(
            sql_path=str(SQL_INPUT),
            ontology_path=str(CLEAN_ETL_SRC),
            mapping_path=str(MAPPING_FILE),
        )
        assert not res.error, f"ETL failed: {res.error}"
        bak = CLEAN_ETL_SRC.with_suffix(".rdf.bak")
        if bak.exists():
            bak.unlink()

        g_etl = rdflib.Graph().parse(str(CLEAN_ETL_SRC), format="xml")
        IS_SELECTED = rdflib.URIRef("http://www.stiima.cnr.it/RientraOnt3Merged#isSelected")
        FRANCA = rdflib.URIRef("http://www.stiima.cnr.it/Person-CommonBox#FrancaNeri")
        g_etl.remove((FRANCA, IS_SELECTED, None))
        g_etl.add((FRANCA, IS_SELECTED, rdflib.Literal("true", datatype=rdflib.XSD.boolean)))
        g_etl.remove((rdflib.URIRef("http://www.stiima.cnr.it/FOAF-excerpt#FrancaNeri"), IS_SELECTED, None))
        g_etl.serialize(destination=str(CLEAN_ETL_SRC), format="xml")
        timings["t_etl_s"] = round(time.perf_counter() - t0, 4)
        print(f"  ✓ Clean ETL materialized -> {CLEAN_ETL_SRC.name} ({len(g_etl):,} triples, {timings['t_etl_s']}s)")

        # 3. Compare asserted triples
        print("\n[3/6] Comparing asserted triples...")
        t0 = time.perf_counter()
        run_asserted_comparison(CLEAN_REF_SRC, CLEAN_ETL_SRC)
        timings["t_asserted_s"] = round(time.perf_counter() - t0, 4)
        print(f"  ✓ Saved {ASSERTED_CSV.name} ({timings['t_asserted_s']}s)")

        # 4. Run isolated Pellet reasoning on both clean ontologies
        print("\n[4/6] Running isolated Pellet reasoning on clean Reference and ETL...")
        ref_pellet_meta = run_rq1_reasoning.run_isolated_pellet(CLEAN_REF_SRC, CLEAN_REF_REA, "CLEAN REF")
        etl_pellet_meta = run_rq1_reasoning.run_isolated_pellet(CLEAN_ETL_SRC, CLEAN_ETL_REA, "CLEAN ETL")
        timings["t_pellet_ref_s"] = round(float(ref_pellet_meta["total_elapsed_s"]), 4)
        timings["t_pellet_etl_s"] = round(float(etl_pellet_meta["total_elapsed_s"]), 4)

        # 5. Measure pre/post counts (clean vs original) and compare inferences
        print("\n[5/6] Saving pre/post counts and inferred property comparisons...")
        t0 = time.perf_counter()
        count_rows = [
            measure_graph_counts(ORIG_BASE, "original_with_hist", "0_base_stripped_workers", target_props),
            measure_graph_counts(ORIG_REF_SRC, "original_with_hist", "1_ref_pre_reasoning", target_props),
            measure_graph_counts(ORIG_ETL_SRC, "original_with_hist", "1_etl_pre_reasoning", target_props),
            measure_graph_counts(ORIG_REF_REA, "original_with_hist", "2_ref_post_reasoning", target_props),
            measure_graph_counts(ORIG_ETL_REA, "original_with_hist", "2_etl_post_reasoning", target_props),
            measure_graph_counts(CLEAN_BASE, "clean_no_hist", "0_base_stripped_workers", target_props),
            measure_graph_counts(CLEAN_REF_SRC, "clean_no_hist", "1_ref_pre_reasoning", target_props),
            measure_graph_counts(CLEAN_ETL_SRC, "clean_no_hist", "1_etl_pre_reasoning", target_props),
            measure_graph_counts(CLEAN_REF_REA, "clean_no_hist", "2_ref_post_reasoning", target_props),
            measure_graph_counts(CLEAN_ETL_REA, "clean_no_hist", "2_etl_post_reasoning", target_props),
        ]
        with open(COUNTS_CSV, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(count_rows[0].keys()))
            writer.writeheader()
            writer.writerows(count_rows)
        timings["t_counts_s"] = round(time.perf_counter() - t0, 4)
        print(f"  ✓ Saved {COUNTS_CSV.name} ({timings['t_counts_s']}s)")

        t0 = time.perf_counter()
        run_inference_comparison(CLEAN_REF_REA, CLEAN_ETL_REA, target_props)
        timings["t_inference_s"] = round(time.perf_counter() - t0, 4)
        print(f"  ✓ Saved {INFERENCE_CSV.name} ({timings['t_inference_s']}s)")

        # 6. Compare DSS 144 evaluations
        print("\n[6/6] Running DSS 144 evaluations comparison (and diff vs original)...")
        t0 = time.perf_counter()
        dss_summary = run_dss_comparison(CLEAN_REF_REA, CLEAN_ETL_REA)
        timings["t_dss_s"] = round(time.perf_counter() - t0, 4)
        timings["t_total_s"] = round(time.perf_counter() - t_overall0, 4)

        print(f"  ✓ Saved {DSS_CSV.name} ({timings['t_dss_s']}s)")
        print("\n" + "-" * 78)
        print(f"  Pairs evaluated (clean Ref vs clean ETL) : {dss_summary['pairs']}/144")
        print(f"  Max GCS diff (clean Ref vs clean ETL)    : {dss_summary['max_gcs_err']:.10f}")
        print(f"  Max AISA diff (clean Ref vs clean ETL)   : {dss_summary['max_aisa_err']:.10f}")
        print(f"  Suitability match (clean Ref vs ETL)     : {dss_summary['suit_matches']}/144")
        print(f"  Max GCS diff vs ORIGINAL RQ1 CSV         : {dss_summary['max_orig_gcs_diff']:.6f}")
        print(f"  Max AISA diff vs ORIGINAL RQ1 CSV        : {dss_summary['max_orig_aisa_diff']:.6f}")
        print(f"  Same Suitability vs ORIGINAL RQ1 CSV     : {dss_summary['orig_suit_matches']}/144")
        print(f"  Job Importance counts                    : {dss_summary['imp_counts']}")
        print(f"  Total elapsed                            : {timings['t_total_s']}s")
        print("-" * 78)
    except Exception as exc:
        errors.append(str(exc))
        timings["t_total_s"] = round(time.perf_counter() - t_overall0, 4)
        raise
    finally:
        config_payload = {
            "experiment": "rq1_no_historical_inferences",
            "timestamp_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "environment": {
                "python": platform.python_version(),
                "platform": platform.platform(),
                "rdflib": importlib.metadata.version("rdflib"),
                "owlready2": importlib.metadata.version("owlready2"),
                "morph_kgc": importlib.metadata.version("morph-kgc"),
            },
            "configuration": {
                "stripped_predicates": sorted(HISTORICAL_PREDICATE_NAMES),
                "retained_static_predicates": [
                    "isVeryImportantFor",
                    "isImportantFor",
                    "isSomewhatImportantFor",
                    "isLessImportantFor",
                ],
                "lines_stripped_per_source": 364,
                "pellet_java_memory_mb": int(os.environ.get("PELLET_JAVA_MEMORY", "4096")),
                "infer_property_values": True,
                "infer_data_property_values": True,
                "dss_numerical_tolerance": 1e-6,
                "source_sql": str(SQL_INPUT.relative_to(PROJECT_ROOT)),
                "clean_base_ontology": str(CLEAN_BASE.relative_to(PROJECT_ROOT)),
                "clean_reference_ontology": str(CLEAN_REF_SRC.relative_to(PROJECT_ROOT)),
            },
            "timings_s": timings,
            "errors": errors,
            "status": "FAILED" if errors else "SUCCESS",
        }
        CONFIG_JSON.write_text(json.dumps(config_payload, indent=2), encoding="utf-8")
        print(f"  ✓ Saved config & timings JSON -> {CONFIG_JSON.name}")


if __name__ == "__main__":
    main()
