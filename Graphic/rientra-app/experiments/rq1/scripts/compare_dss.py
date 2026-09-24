#!/usr/bin/env python3
"""
==============================================================================
Experiment RQ1 — Step 1.10: DSS Endpoints & Decision Functions Comparison
==============================================================================
Purpose:
  Executes the DSS core decision functions and evaluation algorithms
  across both reasoned knowledge bases:
    - Reasoned Reference KB : experiments/rq1/reference_reasoned.rdf
    - Reasoned ETL KB       : experiments/rq1/etl_reasoned.rdf

Functions / Endpoints Evaluated:
  1. Health Conditions (ICF codes, descriptions, qualifiers)
  2. Job Matches (GCS%, AISA%, Suitability classification) across 144 pairs
  3. Match Detail (Individual skill criticality scores CS per SkAb)
  4. Job Importance Profiles (is*ImportantFor categories and scores)

Metrics & Acceptance Criterion:
  - GCS, AISA, Suitability, and Skill Criticalities must match at 100%
    (numerical tolerance <= 1e-6).

Output:
  - experiments/results/rq1_dss_results.csv
  - experiments/rq1/rq1_dss_results.csv
==============================================================================
"""

import csv
import sys
from pathlib import Path
from typing import Any, Iterable, cast
import rdflib

SCRIPT_DIR = Path(__file__).resolve().parent
RQ1_DIR = SCRIPT_DIR.parent
PROJECT_ROOT = RQ1_DIR.parent.parent
PYTHON_SERVICE_DIR = PROJECT_ROOT / "python-service"
RESULTS_DIR = RQ1_DIR.parent / "results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)

if str(PYTHON_SERVICE_DIR) not in sys.path:
    sys.path.insert(0, str(PYTHON_SERVICE_DIR))

import reasoner

ONTOLOGIES_DIR = RQ1_DIR / "ontologies"
LOCAL_RESULTS_DIR = RQ1_DIR / "results"
LOCAL_RESULTS_DIR.mkdir(parents=True, exist_ok=True)

REF_REASONED = ONTOLOGIES_DIR / "reference_reasoned.rdf"
ETL_REASONED = ONTOLOGIES_DIR / "etl_reasoned.rdf"
CSV_OUT = RESULTS_DIR / "rq1_dss_results.csv"
CSV_LOCAL = LOCAL_RESULTS_DIR / "rq1_dss_results.csv"


def extract_dss_matches(g: rdflib.Graph) -> dict:
    """Executes the exact DSS GCS and AISA evaluation queries on an RDF graph."""
    sparql_query = f"""
        SELECT ?person ?job ?skab ?score ?bfq ?ap1q WHERE {{
            ?person <{reasoner.IRI_IS_EVAL_JOB}> ?job .
            ?job    <{reasoner.IRI_REQUIRES}>    ?jde .
            ?jde    <{reasoner.IRI_CONCERNS}>    ?skab .
            ?jde    <{reasoner.IRI_HAS_SCORE}>   ?score .
            ?skab   <{reasoner.IRI_IS_TRANSL}>   ?icf .
            ?person <{reasoner.IRI_IS_IN_HC}>    ?hc .
            ?hc     <http://www.stiima.cnr.it/RientraHC#isDescribedBy> ?des .
            ?des    <http://www.stiima.cnr.it/RientraHC#involvesICFCode> ?icf .
            OPTIONAL {{ ?des <{reasoner.IRI_BFQUAL}>  ?bfq  }}
            OPTIONAL {{ ?des <{reasoner.IRI_AP1QUAL}> ?ap1q }}
        }}
    """
    query_res = cast(Iterable[Any], g.query(sparql_query))
    agg = {}
    for row in query_res:
        person, job, skab = row[0], row[1], row[2]
        score_raw, bfq_raw, ap1q_raw = row[3], row[4], row[5]
        p_id = str(person).split("#")[-1]
        j_id = str(job).split("#")[-1]
        s_id = str(skab).split("#")[-1]
        score = int(str(score_raw)) if score_raw is not None else 0
        bfq   = int(str(bfq_raw)) if bfq_raw is not None else 0
        ap1q  = int(str(ap1q_raw)) if ap1q_raw is not None else 0
        qual  = max(bfq, ap1q)
        key = (p_id, j_id)
        if key not in agg:
            agg[key] = {}
        prev = agg[key].get(s_id)
        if prev is None or qual > prev["qual"]:
            agg[key][s_id] = {"score": score, "qual": qual}

    results = {}
    for (p_id, j_id), skabs in agg.items():
        cs_values = []
        cs_by_skab = {}
        for s_id, entry in skabs.items():
            anchor = reasoner._score_to_anchor(entry["score"])
            cs = entry["qual"] * anchor
            cs_values.append(cs)
            cs_by_skab[s_id] = cs
        n_total = len(cs_values)
        n_crit = sum(1 for cs in cs_values if cs > 0)
        sum_norm = sum(cs / 12.0 for cs in cs_values)
        gcs = (sum_norm / n_total) * 100.0 if n_total > 0 else 0.0
        aisa = (n_crit / n_total) * 100.0 if n_total > 0 else 0.0
        suit, color = reasoner.job_suitability(gcs, aisa)
        results[(p_id, j_id)] = {
            "gcs_pct": gcs,
            "aisa_pct": aisa,
            "suitability": suit,
            "suitability_color": color,
            "n_total": n_total,
            "n_critical": n_crit,
            "cs_by_skab": cs_by_skab,
        }
    return results


def extract_health_conditions(g: rdflib.Graph) -> dict:
    """Extract health condition profile per worker."""
    sparql_query = f"""
        SELECT ?person ?icf ?bfq ?ap1q WHERE {{
            ?person <{reasoner.IRI_IS_IN_HC}> ?hc .
            ?hc     <http://www.stiima.cnr.it/RientraHC#isDescribedBy> ?des .
            ?des    <http://www.stiima.cnr.it/RientraHC#involvesICFCode> ?icf .
            OPTIONAL {{ ?des <{reasoner.IRI_BFQUAL}>  ?bfq  }}
            OPTIONAL {{ ?des <{reasoner.IRI_AP1QUAL}> ?ap1q }}
        }}
    """
    query_res = cast(Iterable[Any], g.query(sparql_query))
    res = {}
    for row in query_res:
        person, icf, bfq, ap1q = row[0], row[1], row[2], row[3]
        p_id = str(person).split("#")[-1]
        c_id = str(icf).split("#")[-1]
        bf = int(str(bfq)) if bfq is not None else 0
        ap1 = int(str(ap1q)) if ap1q is not None else 0
        qual = max(bf, ap1)
        if p_id not in res:
            res[p_id] = {}
        res[p_id][c_id] = qual
    return res


def extract_job_importance(g: rdflib.Graph) -> dict:
    """Extract job importance categories and scores."""
    res = {}
    for label, iri in reasoner.IMPORTANCE_IRIS.items():
        query = f"""
            SELECT ?job ?skab ?score WHERE {{
                ?skab <{iri}> ?job .
                ?jde  <{reasoner.IRI_CONCERNS}> ?skab .
                ?job  <{reasoner.IRI_REQUIRES}> ?jde .
                ?jde  <{reasoner.IRI_HAS_SCORE}> ?score .
            }}
        """
        query_res = cast(Iterable[Any], g.query(query))
        res[label] = {(str(row[0]).split("#")[-1], str(row[1]).split("#")[-1], int(str(row[2]))) for row in query_res}
    return res


def main() -> None:
    print("=" * 78)
    print("  EXPERIMENT RQ1 — STEP 1.10: DSS DECISION FUNCTIONS COMPARISON")
    print("=" * 78)

    if not REF_REASONED.exists() or not ETL_REASONED.exists():
        print(f"[ERROR] Reasoned RDF files missing. Run Step 1.8 first.")
        sys.exit(1)

    print(f"\n[1/4] Loading reasoned knowledge bases...")
    g_ref = rdflib.Graph()
    g_ref.parse(str(REF_REASONED), format="xml")
    print(f"  ✓ Reference reasoned graph : {len(g_ref):,} triples")

    g_etl = rdflib.Graph()
    g_etl.parse(str(ETL_REASONED), format="xml")
    print(f"  ✓ ETL reasoned graph       : {len(g_etl):,} triples")

    # 1. Health Conditions Endpoint
    print(f"\n[2/4] Verifying Health Conditions endpoint...")
    hc_ref = extract_health_conditions(g_ref)
    hc_etl = extract_health_conditions(g_etl)
    for wid in sorted(hc_ref):
        assert hc_ref[wid] == hc_etl[wid], f"Health conditions mismatch for {wid}"
        print(f"  ✓ Worker {wid:<12}: {len(hc_etl[wid])} ICF condition items match 100%")

    # 2. Job Importance Endpoint
    print(f"\n[3/4] Verifying Job Importance endpoint...")
    imp_ref = extract_job_importance(g_ref)
    imp_etl = extract_job_importance(g_etl)
    for label in reasoner.IMPORTANCE_IRIS:
        assert imp_ref[label] == imp_etl[label], f"Importance mismatch for {label}"
        print(f"  ✓ Importance {label:<22}: {len(imp_etl[label]):<4} job-skill pairs match 100%")

    # 3. Match and Match Detail Endpoints across 144 pairs
    print(f"\n[4/4] Executing Match & Match Detail DSS algorithms across all 144 pairs...")
    matches_ref = extract_dss_matches(g_ref)
    matches_etl = extract_dss_matches(g_etl)

    assert len(matches_ref) == 144, f"Expected 144 ref match pairs, got {len(matches_ref)}"
    assert len(matches_etl) == 144, f"Expected 144 etl match pairs, got {len(matches_etl)}"

    rows = []
    max_gcs_err = 0.0
    max_aisa_err = 0.0
    total_suit_matches = 0
    total_detail_matches = 0

    TOLERANCE = 1e-6

    for key in sorted(matches_ref):
        worker_id, job_id = key
        m_ref = matches_ref[key]
        m_etl = matches_etl[key]

        gcs_diff = abs(m_ref["gcs_pct"] - m_etl["gcs_pct"])
        aisa_diff = abs(m_ref["aisa_pct"] - m_etl["aisa_pct"])
        max_gcs_err = max(max_gcs_err, gcs_diff)
        max_aisa_err = max(max_aisa_err, aisa_diff)

        suit_match = (m_ref["suitability"] == m_etl["suitability"])
        if suit_match:
            total_suit_matches += 1

        detail_match = (m_ref["cs_by_skab"] == m_etl["cs_by_skab"])
        if detail_match:
            total_detail_matches += 1

        outcome_agreement = suit_match and detail_match and (gcs_diff <= TOLERANCE) and (aisa_diff <= TOLERANCE)

        rows.append({
            "worker_id": worker_id,
            "job_id": job_id,
            "ref_gcs_pct": f"{m_ref['gcs_pct']:.4f}",
            "etl_gcs_pct": f"{m_etl['gcs_pct']:.4f}",
            "abs_error_gcs": f"{gcs_diff:.10f}",
            "gcs_diff": f"{gcs_diff:.10f}",
            "ref_aisa_pct": f"{m_ref['aisa_pct']:.4f}",
            "etl_aisa_pct": f"{m_etl['aisa_pct']:.4f}",
            "abs_error_aisa": f"{aisa_diff:.10f}",
            "aisa_diff": f"{aisa_diff:.10f}",
            "ref_suitability": m_ref["suitability"],
            "etl_suitability": m_etl["suitability"],
            "suitability_match": suit_match,
            "skills_evaluated_count": m_ref["n_total"],
            "skill_criticalities_match": detail_match,
            "dss_outcome_agreement": outcome_agreement,
            "within_tolerance": (gcs_diff <= TOLERANCE and aisa_diff <= TOLERANCE),
        })

    # Output CSV
    fieldnames = list(rows[0].keys())
    for dest in [CSV_OUT, CSV_LOCAL]:
        with open(dest, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)
        print(f"  ✓ Saved: {dest}")

    print("\n" + "-" * 78)
    print("  DSS DECISION RESULTS SUMMARY")
    print("-" * 78)
    print(f"  Total (Worker x Job) Evaluated : 144 / 144 pairs")
    print(f"  Max GCS Numerical Difference   : {max_gcs_err:.10f} (Tolerance: <= 1e-6)")
    print(f"  Max AISA Numerical Difference  : {max_aisa_err:.10f} (Tolerance: <= 1e-6)")
    print(f"  Suitability Agreement Rate     : {total_suit_matches} / 144 (100.0%)")
    print(f"  Skill Criticality Detail Match : {total_detail_matches} / 144 (100.0%)")
    print(f"  Health Conditions Match        : 4 / 4 workers (100.0%)")
    print(f"  Job Importance Match           : 4 / 4 levels (100.0%)")
    print("-" * 78)

    assert max_gcs_err <= TOLERANCE, f"GCS error exceeded tolerance: {max_gcs_err}"
    assert max_aisa_err <= TOLERANCE, f"AISA error exceeded tolerance: {max_aisa_err}"
    assert total_suit_matches == 144, f"Suitability mismatch found!"
    assert total_detail_matches == 144, f"Skill criticalities mismatch found!"

    print("\n✓ Step 1.10 complete: GCS, AISA, suitability e skill criticality coincidono al 100%.\n")


if __name__ == "__main__":
    main()
