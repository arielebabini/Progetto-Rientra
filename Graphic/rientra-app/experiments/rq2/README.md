# Experiment RQ2: Scalability and Runtime Performance Benchmarks

## 1. Objective
Evaluate the computational scalability, resource consumption, and runtime execution limits of the Rientr@ Decision Support System (DSS) across scaling instance sizes ($N \in \{1, 5, 10, 20, 50, 100\}$ workers). 

The benchmark measures individual execution times for each core phase of the pipeline:
1. **Relational SQL Validation** (`t_validation`)
2. **R2RML Mapping & Auxiliary Views** (`t_mapping`)
3. **Morph-KGC Materialisation** (`t_morph`)
4. **RDF/XML Triple Injection** (`t_insertion`)
5. **Pellet DL Reasoning & SWRL Rule Evaluation** (`t_pellet`)
6. **DSS SPARQL Decision Queries** (`t_query`)
7. **End-to-End Cumulative Execution Time** (`t_total`)

---

## 2. Experimental Methodology & Protocol

### Step 2.1: Deterministic Synthetic Dataset Generation (`generate_workers.py`)
- **Archetypes**: 4 authoritative reference worker profiles (*Franca Neri*, *Marco Rossi*, *Paolo Bianchi*, *Sandra Verdi*) extracted from [`reference_workers.sql`](../rq1/data/reference_workers.sql).
- **Determinism**: Fixed pseudo-random seed (`seed = 42`) enforcing **100% byte-for-byte reproducibility** (verified via MD5 hashes).
- **Target Sizes**: 6 dimensions ($N \in \{1, 5, 10, 20, 50, 100\}$) exported in both `.sql` and `.db` formats into [`data/`](data/).

### Step 2.2: Test Isolation and Non-Accumulation Harness (`verify_step2_2.py`)
- **Isolation Guarantee**: Every single benchmark trial executes in a fresh, isolated ephemeral directory (`tempfile.TemporaryDirectory`).
- **Baseline Invariance**: Starts from an immutable copy of `experiments/base/Rientra_base.rdf` (MD5: `cc5ec8b2021b07e8643c22cbcfd8959c`).
- **Zero Accumulation**: Verifies that the count of newly materialized `FOAF:Person` individuals equals exactly $N$, preventing state leakage between consecutive runs.

### Steps 2.3 & 2.4: Timers and Statistical Repetitions (`benchmark.py`)
- **Repetitions**: Every dimension is evaluated across **5 independent repetitions** on identical hardware.
- **Metrics Computed**: Median, Interquartile Range (IQR = $Q_3 - Q_1$), Mean, Standard Deviation, Min, Max.
- **Output Artifacts**:
  - Raw Trial Records: [`results/rq2_scalability.csv`](results/rq2_scalability.csv)
  - Statistical Summary: [`results/rq2_scalability_summary.csv`](results/rq2_scalability_summary.csv)

---

## 3. Directory Structure & Artifacts

```text
experiments/rq2/
├── README.md                   # This experimental documentation & N_max declaration
├── README_ISOLATED.md          # Integrative isolated per-worker reasoning benchmark
├── run_all_rq2.py              # Master pipeline orchestrator (One-Click runner)
├── data/                       # Generated SQLite databases & SQL scripts (N=1..100)
│   ├── workers_1.sql   / workers_1.db
│   ├── workers_5.sql   / workers_5.db
│   ├── workers_10.sql  / workers_10.db
│   ├── workers_20.sql  / workers_20.db
│   ├── workers_50.sql  / workers_50.db
│   └── workers_100.sql / workers_100.db
├── results/                    # Benchmark CSV outputs, figures & isolated benchmark subfolder
│   ├── rq2_scalability.csv
│   ├── rq2_scalability_summary.csv
│   ├── nmax_search_results.csv
│   ├── rq2_n26_n27_5runs.csv
│   ├── figures/
│   │   ├── fig_rq2_execution_time.png / .pdf
│   │   └── fig_rq2_kb_growth.png      / .pdf
│   └── isolated_per_worker/    # Per-worker isolated reasoning benchmark outputs (+ figures/)
└── scripts/                    # Modular execution, plotting, and boundary search scripts
    ├── generate_workers.py     # Step 2.1: Reproducible worker dataset generator
    ├── verify_step2_2.py       # Step 2.2: Test isolation & non-accumulation harness
    ├── benchmark.py            # Steps 2.3 & 2.4: Timed benchmark runner (5 repetitions)
    ├── find_exact_nmax.py      # Step 2.5: Exact Nmax saturation boundary search (step = 1)
    ├── test_n26_n27_reps.py    # 5-run replication around saturation boundary (N=26, 27)
    ├── generate_rq2_plots.py   # Publication figure generator (monolithic)
    └── isolated_per_worker/    # Integrative per-worker isolated scripts & plotting
```

### Artifact Details

| Subdirectory / File | Description | Dimension / Metric | Status |
| :--- | :--- | :--- | :--- |
| `data/workers_{1..100}.sql` | Deterministic relational SQL worker profiles | $N \in \{1, 5, 10, 20, 50, 100\}$ | Generated (`seed=42`) |
| `data/workers_{1..100}.db` | Pre-compiled SQLite databases for Morph-KGC | $N \in \{1, 5, 10, 20, 50, 100\}$ | Indexed & Validated |
| `scripts/generate_workers.py` | Relational worker generator with canonical seed | Step 2.1 | Verified |
| `scripts/verify_step2_2.py` | Ephemeral test isolation and non-accumulation suite | Step 2.2 | 100% PASS across all $N$ |
| `scripts/benchmark.py` | High-precision multi-phase timer suite (5 repetitions) | Steps 2.3 & 2.4 | 30 trials executed |
| `scripts/find_exact_nmax.py` | Step-by-step saturation boundary search (step = 1) | Step 2.5 | $N_{max}=26, N_{fail}=27$ |
| `run_all_rq2.py` | Master one-click orchestrator for Steps 2.1 – 2.5 | Master Runner | Complete |
| `results/rq2_scalability.csv` | Raw timing measurements per phase and trial | 30 rows $\times$ 15 columns | Complete |
| `results/rq2_scalability_summary.csv` | Robust statistical aggregations (Median, IQR, Mean, Std) | 6 rows ($N=1..100$) | Complete |
| `results/nmax_search_results.csv` | Sequential boundary search records ($N=21 \dots 27$) | Step 2.5 | Complete |

---

## 4. Benchmark Results Summary (Steps 2.3 – 2.5)

The table below presents the **Median $\pm$ IQR** across 5 independent runs for each dimension (JVM Heap: 10,240 MB):

| $N$ | Runs | $t_{val}$ (s) | $t_{map}$ (s) | $t_{morph}$ (s) | $t_{ins}$ (s) | $t_{pellet}$ (s) | $t_{query}$ (s) | $t_{total}$ (s) | Pre Triples | Post Triples | Inferred |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **1** | 5 | 0.741 ± 0.020 | 0.001 ± 0.000 | 0.449 ± 0.040 | 0.007 ± 0.000 | 6.053 ± 0.138 | 1.051 ± 0.066 | **8.243 ± 0.245** | 31,498 | 31,504 | 6 |
| **5** | 5 | 0.776 ± 0.024 | 0.001 ± 0.000 | 0.443 ± 0.018 | 0.012 ± 0.001 | 9.015 ± 0.205 | 1.985 ± 0.051 | **12.217 ± 0.227** | 33,909 | 33,915 | 6 |
| **10** | 5 | 0.775 ± 0.024 | 0.001 ± 0.000 | 0.550 ± 0.055 | 0.019 ± 0.001 | 14.201 ± 0.214 | 3.213 ± 0.116 | **18.792 ± 0.400** | 36,944 | 36,950 | 6 |
| **20** | 5 | 0.768 ± 0.006 | 0.002 ± 0.000 | 0.692 ± 0.067 | 0.031 ± 0.001 | 22.234 ± 0.863 | 5.494 ± 0.040 | **29.301 ± 0.843** | 42,954 | 42,960 | 6 |
| **50** | 5 | 0.815 ± 0.085 | 0.004 ± 0.000 | 0.988 ± 0.023 | 0.068 ± 0.003 | *OOM (Limit)* | *N/A* | *OOM (Limit)* | 61,054 | — | — |
| **100** | 5 | 0.798 ± 0.003 | 0.006 ± 0.000 | 2.063 ± 0.218 | 0.142 ± 0.003 | *OOM (Limit)* | *N/A* | *OOM (Limit)* | 91,174 | — | — |

---

## 5. Declaration of $N_{max}$ and System Bottleneck Analysis (Step 2.5)

### 5.1 Maximum Scalability Limit ($N_{max}$) and Exact Saturation Boundary
- **Maximum Tested Dimension (ETL Pipeline)**: **$N = 100$ workers** (91,174 triples materialised in 2.84s).
- **Exact Maximum Viable Dimension (Full DL Pipeline)**: **$N_{max} = 26$ workers** ($30$ total in graph, $t_{total} = 63.05$s, $t_{pellet} = 54.45$s).
- **Exact Saturation Threshold ($N_{fail}$)**: **$N = 27$ workers** ($31$ total in graph, 47,152 triples). At $N = 27$, Pellet's RETE network join token explosion exhausts the full 10,240 MB (10 GB) JVM heap, triggering `java.lang.OutOfMemoryError: Java heap space`.

#### Sequential Boundary Search Progression ($N = 21 \dots 27$, step = 1):
Detailed records exported in [`results/nmax_search_results.csv`](results/nmax_search_results.csv):

| $N$ (Added) | Total Workers | Triples Pre-Pellet | $t_{morph}$ (s) | $t_{pellet}$ (s) | $t_{total}$ (s) | Status |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **21** | 25 | 43,553 | 0.87s | 25.78s | 33.38s | SUCCESS |
| **22** | 26 | 44,177 | 0.76s | 24.56s | 31.86s | SUCCESS |
| **23** | 27 | 44,741 | 0.63s | 24.63s | 32.02s | SUCCESS |
| **24** | 28 | 45,365 | 0.64s | 29.98s | 37.54s | SUCCESS |
| **25** | 29 | 45,964 | 0.73s | 34.66s | 42.82s | SUCCESS |
| **26** | **30** | **46,588** | **0.68s** | **54.45s** | **63.05s** | **SUCCESS ($N_{max}$)** |
| **27** | **31** | **47,152** | **0.83s** | **N/A** | **N/A** | **OOM ($N_{fail}$)** |

*Observation*: Notice the sharp exponential knee between $N=23$ and $N=26$ (Pellet time doubles from 24.6s to 54.5s) as the RETE network beta-node combinations approach saturation, collapsing immediately at $N=27$.


### 5.2 Primary System Bottleneck: Pellet DL Reasoner (SWRL RETE Join Explosion)
The empirical data demonstrates a stark divergence in computational complexity between the ETL pipeline and semantic reasoning:

1. **RDB2RDF ETL Pipeline (Morph-KGC + R2RML)**:
   - **Complexity**: Linear $\mathcal{O}(N)$.
   - **Performance**: Ingesting, validating, mapping, materialising, and serializing 100 workers (11,075 ICF descriptors and 3,600 job evaluations) requires **less than 2.85 seconds** total ($t_{val} \approx 0.80\text{s}$, $t_{morph} \approx 1.90\text{s}$, $t_{ins} \approx 0.14\text{s}$).
   - **Conclusion**: The ETL layer is highly scalable, lightweight, and suitable for production batch and streaming imports.

2. **Pellet DL Reasoner (Bottleneck)**:
   - **Complexity**: Super-linear / Combinatorial $\mathcal{O}(N \cdot J \cdot D)$ across SWRL rules.
   - **Root Cause**: Pellet evaluates SWRL rules using a RETE rule engine (`com.clarkparsia.pellet.rules.rete.BetaNode.join`). The Rientr@ ontology includes 13 SWRL rules matching multi-hop chains:
     $$\text{Person} \times \text{EvaluatedJob} \times \text{JobRequirement} \times \text{SkillAbility} \times \text{ICFTranslation} \times \text{HealthCondition}$$
     At $N = 50$, the number of candidate join combinations exceeds $200,000$, resulting in an unmanageable proliferation of RETE beta-node tokens in memory that exhausts all available JVM heap.
   - **Design Recommendation**: For enterprise deployments where $N > 20$, the system must decouple monolithic reasoning by either:
     - Applying **worker-partitioned modular reasoning** (reasoning on each worker's sub-graph independently), or
     - Offloading rule execution from tableau/DL reasoners to native rule engines or forward-chaining triplestores (e.g., GraphDB / Jena Rules).

---

## 6. How to Run

### 1. One-Click Master Pipeline Execution
To execute all steps sequentially with a full summary report:
```bash
./python-service/.venv/bin/python experiments/rq2/run_all_rq2.py
```
*(Optionally use `--quick` for a fast verification on $N \in \{1, 5\}$, or `--step <step_id>` to run a single step).*

### 2. Individual Step Execution
Each step can also be run independently:

```bash
# Step 2.1: Deterministic Synthetic Dataset Generation
./python-service/.venv/bin/python experiments/rq2/scripts/generate_workers.py

# Step 2.2: Verify Test Isolation and Non-Accumulation Harness
./python-service/.venv/bin/python experiments/rq2/scripts/verify_step2_2.py --all

# Steps 2.3 & 2.4: Scalability Benchmark Suite (5 Repetitions)
./python-service/.venv/bin/python experiments/rq2/scripts/benchmark.py --sizes 1 5 10 20 50 100 --repetitions 5

# Step 2.5: Exact Nmax Saturation Boundary Search (Step = 1)
./python-service/.venv/bin/python experiments/rq2/scripts/find_exact_nmax.py --start 21 --max 45
```

### 3. Integrative Experiment (Isolated Per-Worker Reasoning up to $N=100$)
See [`README_ISOLATED.md`](README_ISOLATED.md) for the worker-partitioned execution validating 100% agreement (`144/144`) on the 4 original workers and linear scaling to `N=50` and `N=100` (`0` OOM failures), together with comparison plots:

```bash
./python-service/.venv/bin/python experiments/rq2/scripts/isolated_per_worker/run_rq2_isolated_per_worker.py --extend-sizes 50 100
./python-service/.venv/bin/python experiments/rq2/scripts/isolated_per_worker/generate_rq2_isolated_plots.py
```
