# Experiment: Negative Controls (Controlled Mutation Detection)

## Differences Compared to RQ1 & Robustness
- Unlike [`experiments/robustness/`](../robustness/README.md) (which tests pre-ETL SQL validation rejection on malformed SQL inputs before materialization), this separate suite injects controlled single-point mutations **post-ETL directly into the materialized and reasoned RDF graphs** (`Rientra_etl.rdf` and `etl_reasoned.rdf`) to verify that the RQ1 asserted + DSS comparators immediately detect errors and drop below 100% agreement.
- Original RQ1 files and CSVs remain completely untouched.

## Controlled Mutations Tested
0. **`baseline_clean`**: Unmodified graphs (sanity check verifying 100% agreement = `True`, `error_detected = False`).
1. **`NC1_wrong_qualifier`**: Alters `FrancaNeri` descriptor `des_FrancaNeri_b770` (`BFqual`) from `4` to `1`.
2. **`NC2_wrong_icf_code`**: Replaces `FrancaNeri` descriptor `des_FrancaNeri_b770` (`involvesICFCode`) from `b770` to `b9999`.
3. **`NC3_missing_job_link`**: Removes the `(FrancaNeri, isEvaluatedForJob, GemWorker)` edge.

## How to Run
```bash
./python-service/.venv/bin/python experiments/negative_controls/run_negative_controls.py
```

## Outputs
- [`results/negative_controls_summary.csv`](results/negative_controls_summary.csv): Asserted Precision/Recall/F1, DSS error counts, per-test timings, and `error_detected` flags.
- [`results/negative_controls_dss_diffs.csv`](results/negative_controls_dss_diffs.csv): All 44 divergent `(worker, job)` DSS rows (GCS, AISA, Suitability, missing pair) across mutated cases.
- [`results/negative_controls_config.json`](results/negative_controls_config.json): Full run configuration, environment versions, timings, and errors.
