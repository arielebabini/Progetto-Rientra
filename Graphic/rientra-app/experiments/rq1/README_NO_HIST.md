# RQ1 Integrative Experiment — Clean Baseline Without Historical Inferences

## Differences Compared to Original RQ1
In the original RQ1 ontologies ([`reference_source.rdf`](ontologies/reference_source.rdf) and [`Rientra_base_no_reference.rdf`](ontologies/Rientra_base_no_reference.rdf)), **364 historical SWRL-inferred worker assertions** from prior evaluation sessions were already materialized in the baseline (`328` `hasSpecificCriticality` + `36` `matchedJob`).

This integrative experiment keeps all original RQ1 files untouched and repeats the complete RQ1 pipeline on separate `*_no_hist.*` copies after stripping those 364 historical worker assertions prior to ETL and Pellet reasoning:
- Stripped before ETL/Pellet: `328` `hasSpecificCriticality` + `36` `matchedJob` (`0` pre-reasoning).
- Retained static job-importance relations: `2,774` `is*ImportantFor` triples (`116` Very, `820` Important, `984` Somewhat, `854` Less), because removing them causes Pellet's RETE engine to stall (>3 min even at 10 GB JVM heap) due to simultaneous chaining of SWRL Rules 10–13 into Rules 2–9.
- Inferred triples breakdown (`2,962` vs original `3,144`): starting from `0` worker inferences pre-reasoning (`-364`), Pellet deterministically regenerates **`+188` triples** on both Reference and ETL (`36` `matchedJob` + `152` `hasSpecificCriticality` for the selected worker `FrancaNeri`). The remaining `-182` `hasSpecificCriticality` in the original baseline (`334` vs `152`) were legacy assertions from unselected workers of prior sessions and do not affect the `144` DSS evaluations (`0.000000` difference vs original `rq1_dss_results.csv`).

## How to Run
```bash
./python-service/.venv/bin/python experiments/rq1/scripts/no_historical_inferences/run_rq1_no_historical_inferences.py
```

## Outputs
- **Ontologies (`ontologies/no_historical_inferences/`)**:
  - `Rientra_base_no_reference_no_hist.rdf` (28,125 triples)
  - `reference_source_no_hist.rdf` (30,534 triples) / `Rientra_etl_no_hist.rdf` (30,536 triples)
  - `reference_reasoned_no_hist.rdf` (30,722 triples) / `etl_reasoned_no_hist.rdf` (30,724 triples)
- **Results & Configuration (`results/no_historical_inferences/`)**:
  - [`results/no_historical_inferences/rq1_no_hist_counts.csv`](results/no_historical_inferences/rq1_no_hist_counts.csv): Pre/post triple counts and per-property breakdown vs original RQ1.
  - [`results/no_historical_inferences/rq1_no_hist_asserted_results.csv`](results/no_historical_inferences/rq1_no_hist_asserted_results.csv): Asserted triples Precision/Recall/F1 (591/591 = 100%).
  - [`results/no_historical_inferences/rq1_no_hist_inference_results.csv`](results/no_historical_inferences/rq1_no_hist_inference_results.csv): Inferred properties agreement (2,962/2,962 = 100%; Pellet regenerates all 36 `matchedJob` + 152 `hasSpecificCriticality` for `FrancaNeri`).
  - [`results/no_historical_inferences/rq1_no_hist_dss_results.csv`](results/no_historical_inferences/rq1_no_hist_dss_results.csv): All 144 `(worker, job)` DSS evaluations + numerical diff against original `rq1_dss_results.csv` (0 differences across all 144 pairs).
  - [`results/no_historical_inferences/rq1_no_hist_config.json`](results/no_historical_inferences/rq1_no_hist_config.json): Exact configuration, environment versions, stage timings (`170.77s` total), and errors (`[]`).
