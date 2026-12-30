# RQ2 Integrative Experiment — Isolated Per-Worker ETL & Pellet Reasoning

## Differences Compared to Original RQ2
In the original RQ2 benchmark ([`scripts/benchmark.py`](scripts/benchmark.py)), all `4 + N` workers were loaded into the same ontology graph simultaneously and reasoned over in a single monolithic `sync_reasoner_pellet()` call, exhausting 10 GB JVM heap (`OutOfMemoryError`) at `N=27` (31 total workers).

This integrative experiment keeps all original RQ2 scripts and CSVs untouched and executes ETL, Pellet reasoning, and DSS SPARQL evaluation **strictly one worker at a time** in an isolated temporary directory and fresh `owlready2.World`:
- Each worker starts from the worker-free base ontology ([`../rq1/ontologies/Rientra_base_no_reference.rdf`](../rq1/ontologies/Rientra_base_no_reference.rdf), 28,489 triples).
- Each worker is marked `isSelected=true` so SWRL criticality rules fire for that worker, then the graph is discarded before the next worker.
- Production DSS anchor/suitability functions (`reasoner._score_to_anchor` and `reasoner.job_suitability`) are used so Phase 1 can be cross-checked directly against RQ1's 144 monolithic evaluations.

## Phases Executed
1. **Phase 1 (`4_original`)**: Concordance check on `FrancaNeri`, `MarcoRossi`, `PaoloBianchi`, `SandraVerdi` → **144/144** exact match vs monolithic RQ1 (`max_gcs_diff = 0.000000`, `max_aisa_diff = 0.000000`).
2. **Phase 2 (`N_1`, `N_5`, `N_10`, `N_20`, `N_50`, `N_100`)**: Full benchmark across all standard RQ2 sizes (`data/workers_{1,5,10,20,50,100}.sql`) → **100% `SUCCESS`** across all sizes (`0` failures, `0` OOM, `~6.51–7.38s` median per worker; `7.38s`, `35.77s`, `67.67s`, `131.05s`, `347.71s`, `705.15s` wall-clock).

## How to Run
```bash
./python-service/.venv/bin/python experiments/rq2/scripts/isolated_per_worker/run_rq2_isolated_per_worker.py --extend-sizes 1 5 10 20 50 100
./python-service/.venv/bin/python experiments/rq2/scripts/isolated_per_worker/generate_rq2_isolated_plots.py
```

## Outputs (`results/isolated_per_worker/`)
- [`results/isolated_per_worker/rq2_isolated_4orig_agreement.csv`](results/isolated_per_worker/rq2_isolated_4orig_agreement.csv): 144-pair comparison vs monolithic RQ1 ground truth.
- [`results/isolated_per_worker/rq2_isolated_per_worker_runs.csv`](results/isolated_per_worker/rq2_isolated_per_worker_runs.csv): Per-worker execution log (190 rows: `4_original` + `N_1` + `N_5` + `N_10` + `N_20` + `N_50` + `N_100`), timings, triple counts pre/post Pellet, and status/errors.
- [`results/isolated_per_worker/rq2_isolated_summary.csv`](results/isolated_per_worker/rq2_isolated_summary.csv): Aggregated workload statistics (wall-clock total, sums, medians, min/max).
- [`results/isolated_per_worker/rq2_isolated_config.json`](results/isolated_per_worker/rq2_isolated_config.json): Full run configuration, environment versions, summary timings, and failure count.
- [`results/isolated_per_worker/figures/fig_rq2_isolated_execution_time.png`](results/isolated_per_worker/figures/fig_rq2_isolated_execution_time.png) (`.pdf`): Execution time comparison (monolithic OOM vs isolated linear scaling + constant per-worker phase latency).
- [`results/isolated_per_worker/figures/fig_rq2_isolated_kb_growth.png`](results/isolated_per_worker/figures/fig_rq2_isolated_kb_growth.png) (`.pdf`): Active RDF graph size per reasoning step (monolithic cumulative growth vs bounded ~29.1k isolated footprint).
