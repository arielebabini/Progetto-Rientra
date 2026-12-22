#!/usr/bin/env python3
"""
==============================================================================
Experiment: Negative Controls (Controlled Mutation Detection)
==============================================================================
Purpose:
  Verifies that the RQ1 comparison protocol has zero false tolerance by
  intentionally injecting three controlled single-point errors into copies of
  the ETL RDF graphs (`Rientra_etl.rdf` and `etl_reasoned.rdf`) and recording
  all asserted and DSS decision divergences against the reference ground truth.

Mutations Tested:
  0. baseline_clean       : Unmodified graphs (sanity check: 100% agreement).
  1. NC1_wrong_qualifier  : Changes FrancaNeri b770 BFqual from 4 to 1.
  2. NC2_wrong_icf_code   : Replaces FrancaNeri b770 involvesICFCode with b9999.
  3. NC3_missing_job_link : Removes (FrancaNeri, isEvaluatedForJob, GemWorker).

Outputs (in experiments/negative_controls/results/):
  - negative_controls_summary.csv   (asserted & DSS metrics per test case)
  - negative_controls_dss_diffs.csv (all divergent worker-job pairs in DSS)
==============================================================================
"""

from __future__ import annotations

import csv
import datetime
import importlib.metadata
import json
import platform
import sys
import time
from pathlib import Path
from typing import Any

import rdflib

SCRIPT_DIR = Path(__file__).resolve().parent
EXPERIMENTS_DIR = SCRIPT_DIR.parent
PROJECT_ROOT = EXPERIMENTS_DIR.parent
PYTHON_SERVICE_DIR = PROJECT_ROOT / "python-service"
RQ1_SCRIPTS_DIR = EXPERIMENTS_DIR / "rq1" / "scripts"
RQ1_ONT_DIR = EXPERIMENTS_DIR / "rq1" / "ontologies"
RESULTS_DIR = SCRIPT_DIR / "results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)

for p in (str(PYTHON_SERVICE_DIR), str(RQ1_SCRIPTS_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

import compare_asserted
import reasoner

REF_SRC = RQ1_ONT_DIR / "reference_source.rdf"
ETL_SRC = RQ1_ONT_DIR / "Rientra_etl.rdf"
REF_REA = RQ1_ONT_DIR / "reference_reasoned.rdf"
ETL_REA = RQ1_ONT_DIR / "etl_reasoned.rdf"

SUMMARY_CSV = RESULTS_DIR / "negative_controls_summary.csv"
DSS_DIFFS_CSV = RESULTS_DIR / "negative_controls_dss_diffs.csv"
CONFIG_JSON = RESULTS_DIR / "negative_controls_config.json"

FRANCA = rdflib.URIRef("http://www.stiima.cnr.it/Person-CommonBox#FrancaNeri")
DES_B770 = rdflib.URIRef("http://www.stiima.cnr.it/RientraHC#des_FrancaNeri_b770")
ICF_B770 = rdflib.URIRef("http://www.stiima.cnr.it/ICF-exc-coreset#b770")
ICF_B9999 = rdflib.URIRef("http://www.stiima.cnr.it/ICF-exc-coreset#b9999")
GEM_WORKER = rdflib.URIRef("http://www.stiima.cnr.it/JobList#GemWorker")
BF_QUAL = compare_asserted.BF_QUAL
INV_ICF = compare_asserted.INV_ICF
EVAL_JOB = compare_asserted.EVAL_JOB

WORKERS = ["FrancaNeri", "MarcoRossi", "PaoloBianchi", "SandraVerdi"]
TOLERANCE = 1e-6


def evaluate_asserted(g_ref: rdflib.Graph, g_etl: rdflib.Graph) -> dict[str, Any]:
    """Run the exact compare_asserted logic and return summary metrics."""
    tot_tp = tot_fp = tot_fn = 0
    jobs_matched = 0
    icfs_matched = 0
    total_ref_jobs = 0
    total_ref_icfs = 0

    for pid in WORKERS:
        r_prof = compare_asserted.extract_worker_profile(g_ref, pid)
        e_prof = compare_asserted.extract_worker_profile(g_etl, pid)
        nm = (
            r_prof["first_name"] == e_prof["first_name"]
            and r_prof["surname"] == e_prof["surname"]
        )
        r_jobs, e_jobs = r_prof["jobs"], e_prof["jobs"]
        j_tp = len(r_jobs & e_jobs)
        j_fp = len(e_jobs - r_jobs)
        j_fn = len(r_jobs - e_jobs)
        jobs_matched += j_tp
        total_ref_jobs += len(r_jobs)

        r_icfs, e_icfs = r_prof["icfs"], e_prof["icfs"]
        i_tp = sum(1 for c, q in r_icfs.items() if c in e_icfs and e_icfs[c] == q)
        i_fn = sum(1 for c, q in r_icfs.items() if c not in e_icfs or e_icfs[c] != q)
        i_fp = sum(1 for c, q in e_icfs.items() if c not in r_icfs or r_icfs[c] != q)
        icfs_matched += i_tp
        total_ref_icfs += len(r_icfs)

        tot_tp += (1 if nm else 0) + j_tp + i_tp
        tot_fp += (0 if nm else 1) + j_fp + i_fp
        tot_fn += (0 if nm else 1) + j_fn + i_fn

    p = tot_tp / (tot_tp + tot_fp) if (tot_tp + tot_fp) else 0.0
    r = tot_tp / (tot_tp + tot_fn) if (tot_tp + tot_fn) else 0.0
    f1 = (2 * p * r / (p + r)) if (p + r) else 0.0
    return {
        "jobs_matched": jobs_matched,
        "total_ref_jobs": total_ref_jobs,
        "icfs_matched": icfs_matched,
        "total_ref_icfs": total_ref_icfs,
        "tp": tot_tp,
        "fp": tot_fp,
        "fn": tot_fn,
        "precision": p,
        "recall": r,
        "f1": f1,
        "agreement_100pct": (tot_fp == 0 and tot_fn == 0),
    }


def extract_dss_matches_fast(gr: rdflib.Graph) -> dict[tuple[str, str], dict[str, Any]]:
    """
    Exact triple-indexed equivalent of compare_dss.extract_dss_matches()
    for deterministic, fast evaluation across multiple mutated graphs.
    """
    is_eval = rdflib.URIRef(reasoner.IRI_IS_EVAL_JOB)
    req = rdflib.URIRef(reasoner.IRI_REQUIRES)
    conc = rdflib.URIRef(reasoner.IRI_CONCERNS)
    score_p = rdflib.URIRef(reasoner.IRI_HAS_SCORE)
    transl = rdflib.URIRef(reasoner.IRI_IS_TRANSL)
    in_hc = rdflib.URIRef(reasoner.IRI_IS_IN_HC)
    is_desc = rdflib.URIRef(reasoner.IRI_IS_DESCRIBED_BY)
    inv_icf = rdflib.URIRef(reasoner.IRI_INVOLVES_ICF)
    bfq_p = rdflib.URIRef(reasoner.IRI_BFQUAL)
    ap1q_p = rdflib.URIRef(reasoner.IRI_AP1QUAL)

    job_skabs: dict[rdflib.Node, list[tuple[rdflib.Node, int]]] = {}
    for job, _, jde in gr.triples((None, req, None)):
        for skab in gr.objects(jde, conc):
            for sc in gr.objects(jde, score_p):
                job_skabs.setdefault(job, []).append((skab, int(str(sc))))

    skab_icfs: dict[rdflib.Node, list[rdflib.Node]] = {}
    for skab, _, icf in gr.triples((None, transl, None)):
        skab_icfs.setdefault(skab, []).append(icf)

    agg: dict[tuple[str, str], dict[str, dict[str, int]]] = {}
    for person, _, job in gr.triples((None, is_eval, None)):
        p_icfs: dict[rdflib.Node, list[int]] = {}
        for hc in gr.objects(person, in_hc):
            for des in gr.objects(hc, is_desc):
                bf = [int(str(x)) for x in gr.objects(des, bfq_p)]
                ap1 = [int(str(x)) for x in gr.objects(des, ap1q_p)]
                q = max(bf[0] if bf else 0, ap1[0] if ap1 else 0)
                for icf in gr.objects(des, inv_icf):
                    p_icfs.setdefault(icf, []).append(q)

        p_id = str(person).split("#")[-1]
        j_id = str(job).split("#")[-1]
        for skab, score in job_skabs.get(job, []):
            s_id = str(skab).split("#")[-1]
            for icf in skab_icfs.get(skab, []):
                for q in p_icfs.get(icf, []):
                    key = (p_id, j_id)
                    agg.setdefault(key, {})
                    prev = agg[key].get(s_id)
                    if prev is None or q > prev["qual"]:
                        agg[key][s_id] = {"score": score, "qual": q}

    res: dict[tuple[str, str], dict[str, Any]] = {}
    for k, skabs in agg.items():
        cs_vals = []
        cs_map = {}
        for s_id, entry in skabs.items():
            cs = entry["qual"] * reasoner._score_to_anchor(entry["score"])
            cs_vals.append(cs)
            cs_map[s_id] = cs
        n_tot = len(cs_vals)
        n_crit = sum(1 for c in cs_vals if c > 0)
        gcs = (sum(c / 12.0 for c in cs_vals) / n_tot) * 100.0 if n_tot else 0.0
        aisa = (n_crit / n_tot) * 100.0 if n_tot else 0.0
        suit, _ = reasoner.job_suitability(gcs, aisa)
        res[k] = {
            "gcs_pct": gcs,
            "aisa_pct": aisa,
            "suitability": suit,
            "n_total": n_tot,
            "cs_by_skab": cs_map,
        }
    return res


def clone_graph(g: rdflib.Graph) -> rdflib.Graph:
    cloned = rdflib.Graph()
    for triple in g:
        cloned.add(triple)
    return cloned


def evaluate_dss(
    test_id: str,
    ref_dss: dict[tuple[str, str], dict[str, Any]],
    mut_dss: dict[tuple[str, str], dict[str, Any]],
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Compare mutated DSS matches against the reference baseline."""
    missing_keys = sorted(set(ref_dss) - set(mut_dss))
    extra_keys = sorted(set(mut_dss) - set(ref_dss))
    common_keys = sorted(set(ref_dss) & set(mut_dss))

    max_gcs_diff = 0.0
    max_aisa_diff = 0.0
    divergent_pairs = 0
    suit_changes = 0
    skill_mismatches = 0
    diff_rows: list[dict[str, Any]] = []

    for k in sorted(ref_dss):
        r = ref_dss[k]
        if k not in mut_dss:
            divergent_pairs += 1
            diff_rows.append({
                "test_id": test_id,
                "worker_id": k[0],
                "job_id": k[1],
                "status": "MISSING_PAIR",
                "ref_gcs_pct": f"{r['gcs_pct']:.4f}",
                "mutated_gcs_pct": "",
                "gcs_diff": "",
                "ref_aisa_pct": f"{r['aisa_pct']:.4f}",
                "mutated_aisa_pct": "",
                "aisa_diff": "",
                "ref_suitability": r["suitability"],
                "mutated_suitability": "",
                "suitability_changed": True,
                "ref_skills_count": r["n_total"],
                "mutated_skills_count": 0,
            })
            continue

        m = mut_dss[k]
        gd = abs(r["gcs_pct"] - m["gcs_pct"])
        ad = abs(r["aisa_pct"] - m["aisa_pct"])
        max_gcs_diff = max(max_gcs_diff, gd)
        max_aisa_diff = max(max_aisa_diff, ad)

        s_changed = r["suitability"] != m["suitability"]
        cs_diff = r["cs_by_skab"] != m["cs_by_skab"]
        if s_changed:
            suit_changes += 1
        if cs_diff:
            skill_mismatches += 1
        if gd > TOLERANCE or ad > TOLERANCE or s_changed or cs_diff:
            divergent_pairs += 1
            diff_rows.append({
                "test_id": test_id,
                "worker_id": k[0],
                "job_id": k[1],
                "status": "VALUE_MISMATCH",
                "ref_gcs_pct": f"{r['gcs_pct']:.4f}",
                "mutated_gcs_pct": f"{m['gcs_pct']:.4f}",
                "gcs_diff": f"{gd:.6f}",
                "ref_aisa_pct": f"{r['aisa_pct']:.4f}",
                "mutated_aisa_pct": f"{m['aisa_pct']:.4f}",
                "aisa_diff": f"{ad:.6f}",
                "ref_suitability": r["suitability"],
                "mutated_suitability": m["suitability"],
                "suitability_changed": s_changed,
                "ref_skills_count": r["n_total"],
                "mutated_skills_count": m["n_total"],
            })

    dss_ok = (
        len(missing_keys) == 0
        and len(extra_keys) == 0
        and divergent_pairs == 0
        and max_gcs_diff <= TOLERANCE
        and max_aisa_diff <= TOLERANCE
    )
    summary = {
        "dss_pairs_evaluated": len(mut_dss),
        "dss_expected_pairs": len(ref_dss),
        "dss_missing_pairs": len(missing_keys),
        "dss_divergent_pairs": divergent_pairs,
        "dss_suitability_changes": suit_changes,
        "dss_skill_criticality_mismatches": skill_mismatches,
        "max_gcs_diff_pct": f"{max_gcs_diff:.6f}",
        "max_aisa_diff_pct": f"{max_aisa_diff:.6f}",
        "dss_agreement_100pct": dss_ok,
    }
    return summary, diff_rows


def main() -> None:
    print("=" * 78)
    print("  EXPERIMENT: NEGATIVE CONTROLS (CONTROLLED MUTATION DETECTION)")
    print("=" * 78)

    t_overall0 = time.perf_counter()
    t_load0 = time.perf_counter()
    g_ref_src = rdflib.Graph().parse(str(REF_SRC), format="xml")
    g_etl_src = rdflib.Graph().parse(str(ETL_SRC), format="xml")
    g_ref_rea = rdflib.Graph().parse(str(REF_REA), format="xml")
    g_etl_rea = rdflib.Graph().parse(str(ETL_REA), format="xml")

    ref_dss = extract_dss_matches_fast(g_ref_rea)
    assert len(ref_dss) == 144, f"Expected 144 reference pairs, got {len(ref_dss)}"
    t_load_s = round(time.perf_counter() - t_load0, 4)

    cases = [
        (
            "baseline_clean",
            "Unmodified graphs (sanity check)",
            lambda g: None,
        ),
        (
            "NC1_wrong_qualifier",
            "FrancaNeri b770 BFqual altered from 4 to 1",
            lambda g: (
                g.remove((DES_B770, BF_QUAL, None)),
                g.add((DES_B770, BF_QUAL, rdflib.Literal(1, datatype=rdflib.XSD.integer))),
            ),
        ),
        (
            "NC2_wrong_icf_code",
            "FrancaNeri b770 involvesICFCode replaced with b9999",
            lambda g: (
                g.remove((DES_B770, INV_ICF, None)),
                g.add((DES_B770, INV_ICF, ICF_B9999)),
            ),
        ),
        (
            "NC3_missing_job_link",
            "Removed (FrancaNeri, isEvaluatedForJob, GemWorker)",
            lambda g: g.remove((FRANCA, EVAL_JOB, GEM_WORKER)),
        ),
    ]

    summary_rows: list[dict[str, Any]] = []
    all_diff_rows: list[dict[str, Any]] = []
    errors: list[dict[str, str]] = []

    for test_id, desc, mutator in cases:
        t_case0 = time.perf_counter()
        g_src_mut = clone_graph(g_etl_src)
        g_rea_mut = clone_graph(g_etl_rea)
        mutator(g_src_mut)
        mutator(g_rea_mut)

        t_a0 = time.perf_counter()
        assert_res = evaluate_asserted(g_ref_src, g_src_mut)
        t_asserted_s = round(time.perf_counter() - t_a0, 4)

        t_d0 = time.perf_counter()
        mut_dss = extract_dss_matches_fast(g_rea_mut)
        dss_res, diff_rows = evaluate_dss(test_id, ref_dss, mut_dss)
        t_dss_s = round(time.perf_counter() - t_d0, 4)
        t_case_s = round(time.perf_counter() - t_case0, 4)
        all_diff_rows.extend(diff_rows)

        error_detected = not (assert_res["agreement_100pct"] and dss_res["dss_agreement_100pct"])
        row = {
            "test_id": test_id,
            "description": desc,
            "asserted_jobs_matched": f"{assert_res['jobs_matched']}/{assert_res['total_ref_jobs']}",
            "asserted_icfs_matched": f"{assert_res['icfs_matched']}/{assert_res['total_ref_icfs']}",
            "asserted_tp": assert_res["tp"],
            "asserted_fp": assert_res["fp"],
            "asserted_fn": assert_res["fn"],
            "asserted_precision": f"{assert_res['precision']:.4f}",
            "asserted_recall": f"{assert_res['recall']:.4f}",
            "asserted_f1": f"{assert_res['f1']:.4f}",
            "asserted_100pct": assert_res["agreement_100pct"],
            **dss_res,
            "error_detected": error_detected,
            "t_asserted_s": t_asserted_s,
            "t_dss_s": t_dss_s,
            "t_total_s": t_case_s,
        }
        summary_rows.append(row)

        print(
            f"  [{test_id:<20}] P={row['asserted_precision']} R={row['asserted_recall']} F1={row['asserted_f1']} | "
            f"DSS pairs={row['dss_pairs_evaluated']}/144, div={row['dss_divergent_pairs']}, "
            f"suit_chg={row['dss_suitability_changes']}, max_gcs={row['max_gcs_diff_pct']}%, "
            f"max_aisa={row['max_aisa_diff_pct']}% | t={t_case_s}s | detected={error_detected}"
        )

    assert summary_rows[0]["error_detected"] is False, "Clean baseline must show 100% agreement!"
    assert all(r["error_detected"] is True for r in summary_rows[1:]), "A controlled mutation was not detected!"

    with open(SUMMARY_CSV, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(summary_rows[0].keys()))
        writer.writeheader()
        writer.writerows(summary_rows)

    with open(DSS_DIFFS_CSV, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(all_diff_rows[0].keys()))
        writer.writeheader()
        writer.writerows(all_diff_rows)

    t_overall_s = round(time.perf_counter() - t_overall0, 4)
    config_payload = {
        "experiment": "negative_controls",
        "timestamp_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "environment": {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "rdflib": importlib.metadata.version("rdflib"),
        },
        "configuration": {
            "reference_source_rdf": str(REF_SRC.relative_to(PROJECT_ROOT)),
            "etl_source_rdf": str(ETL_SRC.relative_to(PROJECT_ROOT)),
            "reference_reasoned_rdf": str(REF_REA.relative_to(PROJECT_ROOT)),
            "etl_reasoned_rdf": str(ETL_REA.relative_to(PROJECT_ROOT)),
            "dss_numerical_tolerance": TOLERANCE,
            "workers_evaluated": WORKERS,
            "mutations": [{"test_id": tid, "description": d} for tid, d, _ in cases],
        },
        "timings_s": {
            "t_load_baseline_graphs_s": t_load_s,
            "t_total_s": t_overall_s,
            "per_test_case": {
                r["test_id"]: {
                    "t_asserted_s": r["t_asserted_s"],
                    "t_dss_s": r["t_dss_s"],
                    "t_total_s": r["t_total_s"],
                }
                for r in summary_rows
            },
        },
        "errors": errors,
        "status": "SUCCESS",
    }
    CONFIG_JSON.write_text(json.dumps(config_payload, indent=2), encoding="utf-8")

    print(f"\n✓ Saved summary CSV   : {SUMMARY_CSV}")
    print(f"✓ Saved DSS diffs CSV : {DSS_DIFFS_CSV} ({len(all_diff_rows)} divergent rows)")
    print(f"✓ Saved config JSON   : {CONFIG_JSON}\n")


if __name__ == "__main__":
    main()
