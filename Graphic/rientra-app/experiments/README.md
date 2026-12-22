# Rientra DSS — Experiments & Validation Suite

This directory contains the experimental setup, benchmark datasets, execution scripts, and evaluation outputs for validating the Rientra Decision Support System (DSS) across three research questions (**RQ1**, **RQ2**, **RQ3**).

---

## Directory Organization

```text
experiments/
├── README.md               # Overview and experimental protocol
├── base/                   # Baseline artifacts (frozen ontology & environment specs)
│   ├── Rientra_base.rdf    # Master frozen baseline ontology (30,898 triples)
│   ├── swrl_rules_complete.md # Complete 13 SWRL rules extracted from Rientra_base.rdf
│   └── environment.txt     # Exact versions of Python, Java, RDFLib, Owlready2, Morph-KGC, Pellet
├── rq1/                    # RQ1: Validation experiment artifacts & scripts
│   ├── README.md           # RQ1 protocol, provenance note, and benchmark details
│   ├── README_NO_HIST.md   # Integrative RQ1 run stripped of historical worker inferences
│   ├── ontologies/         # Baseline, reference, materialised, and reasoned RDF models (+ no_historical_inferences/)
│   ├── data/               # Reference relational SQL dataset and targets JSON
│   ├── results/            # Local comparison results (original CSVs + no_historical_inferences/)
│   ├── scripts/            # Modular evaluation and comparison scripts (+ no_historical_inferences/)
│   └── run_all_rq1.py      # Master pipeline orchestrator (One-Click runner)
├── rq2/                    # RQ2: Scalability and runtime performance benchmarks
│   ├── README.md           # RQ2 protocol, benchmark metrics, and N_max declaration
│   ├── README_ISOLATED.md  # Integrative isolated per-worker reasoning benchmark (up to N=100)
│   ├── data/               # Relational SQL datasets and SQLite DBs (N=1..100)
│   ├── results/            # Scalability CSVs, figures (+ isolated_per_worker/)
│   ├── scripts/            # Step scripts (benchmark.py, find_exact_nmax.py, ...) + isolated_per_worker/
│   └── run_all_rq2.py      # Master RQ2 runner
├── rq3/                    # RQ3: Generalizability and pipeline reusability on second case study
│   ├── README.md           # RQ3 protocol, refactoring analysis, and query pass metrics
│   ├── case2/              # Second case study (Occupational Diseases & Impairments)
│   ├── results/            # Query results (rq3_results.csv), code tables & adapter_metrics.csv
│   └── scripts/            # Evaluation scripts (evaluate_rq3.py)
├── figures/                # Architecture & ontology figures for publication (.png, .pdf, .svg)
├── negative_controls/      # Negative controls: controlled RDF/DSS mutation detection suite
│   ├── README.md           # Protocol and controlled mutation descriptions
│   ├── run_negative_controls.py # Automated negative-control benchmark runner
│   └── results/            # Saved summary & per-pair DSS diff CSVs
├── robustness/             # Input robustness & ontology integrity test suite (Step 7)
│   ├── README.md           # Robustness taxonomy (12 categories) & integrity protocol
│   ├── invalid_inputs/     # Mutated SQL inputs with injected domain/schema errors
│   └── test_robustness.py  # Automated robustness test runner (100% rejection/integrity)
└── results/                # Aggregated outputs, comparison matrices, and visualisations
```

---

## Research Questions Overview

- **RQ1**: Evaluation of pipeline materialisation fidelity and SWRL task suitability reasoning accuracy compared against an independent ground truth (plus clean-baseline validation without historical inferences in [`rq1/README_NO_HIST.md`](rq1/README_NO_HIST.md)).
- **RQ2**: Computational scalability and execution time of Pellet reasoning and R2RML materialisation across scaling instance sizes (plus worker-isolated reasoning up to $N=100$ in [`rq2/README_ISOLATED.md`](rq2/README_ISOLATED.md)).
- **RQ3**: Generalizability and pipeline reusability on a distinct domain with $\le 5\%$ core modifications (`0.0%` actual) and 100% Query Pass Rate.
- **Negative Controls**: Controlled post-ETL mutation suite (`NC1`–`NC3`) verifying 100% detection sensitivity across asserted triples and DSS endpoints ([`negative_controls/README.md`](negative_controls/README.md)).
- **Robustness**: Systematic rejection of malformed relational inputs with 100% ontology integrity preservation (pre/post SHA-256 match).

---

## Baseline Specification (Step 0.1)

- **Source File**: `python-service/Rientra_base.rdf`
- **Baseline Copy**: `experiments/base/Rientra_base.rdf`
- **MD5 Hash**: `cc5ec8b2021b07e8643c22cbcfd8959c`
- **Triples**: `30,898`
- **Entities**: 36 Job individuals (29 direct `JobList#Job` + 7 specialized subclasses), 4 reference Person individuals (*Franca Neri*, *Marco Rossi*, *Paolo Bianchi*, *Sandra Verdi*) with full ICF health conditions, descriptors, and SWRL rules.

> **Isolation Guarantee**: All experiments must operate on copies or isolated graphs derived from `experiments/base/Rientra_base.rdf`. Under no circumstances should experimental test runners modify `python-service/` runtime files directly.

---

## Provenance of Reference Workers (RQ1 — Step 1.1)

> [!NOTE]
> **Independent Benchmark Confirmation**: The four reference workers (`FrancaNeri`, `MarcoRossi`, `PaoloBianchi`, `SandraVerdi`) and their health condition profiles originate from the STIIMA-CNR domain ontology specification. They were authored manually in Protégé prior to the introduction of the automated Morph-KGC / R2RML ETL pipeline. 
> Because they are completely independent of the import pipeline under test, they provide an unbiased ground-truth standard for validating both graph materialisation and reasoning accuracy in RQ1.

---

## Environment Specifications (Step 0.2)

Recorded in [`base/environment.txt`](base/environment.txt):
- **Python**: `3.14.3`
- **Java Runtime**: `OpenJDK 25.0.2` (Homebrew build 25.0.2)
- **RDFLib**: `7.2.1`
- **Owlready2**: `0.46`
- **Morph-KGC**: `2.10.0`
- **Pellet Reasoner**: `2.3.1` (`pellet-2.3.1.jar`)
- **System**: macOS Darwin (arm64, Apple Silicon)

---

## Scalability Benchmarks & Bottleneck Declaration (RQ2 — Step 2.5)

Detailed experimental protocols, metrics, and documentation are provided in [`rq2/README.md`](rq2/README.md).

- **Maximum Tested Dimension (ETL Pipeline)**: **$N = 100$ workers** (91,174 triples materialised in 2.84s).
- **Exact Maximum Computable Dimension (Full DL Pipeline)**: **$N_{max} = 26$ workers** ($30$ total in graph, $t_{total} = 63.05$s, $t_{pellet} = 54.45$s).
- **Exact Saturation Boundary**: **$N_{fail} = 27$ workers** ($31$ total in graph, 47,152 triples), where Pellet's RETE join evaluation exhausts 10 GB of JVM heap triggering `java.lang.OutOfMemoryError: Java heap space`. In contrast, the Morph-KGC ETL pipeline scales strictly linearly $\mathcal{O}(N)$ up to 100 workers.
- **Worker-Isolated Mitigation**: Running ETL + Pellet + SPARQL strictly one worker at a time ([`rq2/README_ISOLATED.md`](rq2/README_ISOLATED.md)) eliminates graph accumulation (`~29,114` median triples/step) and scales linearly to **$N = 50$ (`347.71s`)** and **$N = 100$ (`705.15s`)** with `0` failures.

