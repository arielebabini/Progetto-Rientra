# Experiment RQ1: Pipeline Materialisation & Reasoning Fidelity

## Objective
Validate that the automated import pipeline (Morph-KGC + R2RML + SQLite) faithfully translates tabular worker profiles into the Rientra OWL ontology and preserves reasoning equivalence (Pellet DL reasoner + SWRL rules) when compared against the manually authored ground truth.

---

## Provenance of Reference Workers (Step 1.1)

The four reference workers:
1. **Franca Neri** (`FrancaNeri`): Severe lower limb motor impairment / post-stroke condition with partial speech and upper body limitations (110 ICF descriptors, 36 evaluated jobs).
2. **Marco Rossi** (`MarcoRossi`): Upper limb / physical manual limitations (115 ICF descriptors, 36 evaluated jobs).
3. **Paolo Bianchi** (`PaoloBianchi`): Sensory and cognitive/attentional limitations (103 ICF descriptors, 36 evaluated jobs).
4. **Sandra Verdi** (`SandraVerdi`): Fine-motor and dexterity limitations (115 ICF descriptors, 36 evaluated jobs).

**Provenance & Independence Confirmation**:
- **Source**: STIIMA-CNR original ontology research group.
- **Method**: Authored manually directly into the OWL / RDF-XML domain ontology (test individuals in Protégé) as reference test cases prior to the conception of the automated Morph-KGC import pipeline.
- **Independence**: None of these workers were generated or imported by the pipeline being evaluated. Consequently, they serve as a strictly independent gold standard for RQ1.

---

## Directory Structure & Artifacts

The experiment directory is organized into modular subdirectories:

```text
experiments/rq1/
├── README.md                   # This documentation
├── README_NO_HIST.md           # Integrative RQ1 run without historical worker inferences
├── run_all_rq1.py              # Master pipeline orchestrator (One-Click runner)
├── ontologies/                 # Ontologies (Reference, Clean Base, ETL, Reasoned)
│   ├── reference_source.rdf
│   ├── Rientra_base_no_reference.rdf
│   ├── Rientra_etl.rdf
│   ├── reference_reasoned.rdf
│   ├── etl_reasoned.rdf
│   └── no_historical_inferences/ # Clean copies stripped of 364 historical worker inferences
├── data/                       # Ground-truth relational data and evaluation targets
│   ├── reference_workers.sql
│   └── inference_targets.json
├── results/                    # Generated experimental metrics and CSV reports
│   ├── rq1_asserted_results.csv
│   ├── rq1_inference_results.csv
│   ├── rq1_dss_results.csv
│   └── no_historical_inferences/ # Counts, asserted, inference & DSS outputs (no_hist)
└── scripts/                    # Individual modular execution scripts
    ├── run_rq1_etl.py          # Step 1.5: Automated pipeline execution
    ├── compare_asserted.py     # Step 1.6: Asserted triples comparison
    ├── run_rq1_reasoning.py    # Step 1.8: Isolated Pellet reasoning
    ├── compare_inferences.py   # Step 1.9: Inferred properties evaluation
    ├── compare_dss.py          # Step 1.10: DSS endpoints & decision engine comparison
    └── no_historical_inferences/ # Integrative clean-baseline runner script
```

### Artifact Details

| Subdirectory / File | Description | Triples / Rows | Status |
| :--- | :--- | :--- | :--- |
| `ontologies/reference_source.rdf` | Stable reference ontology containing the 4 reference workers | 30,898 triples | Immutable ground truth |
| `ontologies/Rientra_base_no_reference.rdf` | Clean base ontology with reference workers and descriptors removed | 28,489 triples (0 worker triples) | Clean target base |
| `ontologies/Rientra_etl.rdf` | Output ontology after automated materialisation | 30,900 triples | Validated (100% P/R/F1) |
| `ontologies/reference_reasoned.rdf` | Reasoned reference ontology (Pellet + SWRL) | 30,904 triples | Consistent: True |
| `ontologies/etl_reasoned.rdf` | Reasoned ETL ontology (Pellet + SWRL) | 30,906 triples | Consistent: True |
| `data/reference_workers.sql` | Relational SQL dataset describing the exact same 4 workers, ICF codes, qualifiers, and jobs | 4 persons, 443 ICF items, 144 job evals | Ground-truth input |
| `data/inference_targets.json` | Specification of all target properties used by the DSS decision engine | 6 SWRL properties + taxonomies | Verified |
| `results/rq1_asserted_results.csv` | Entity-by-entity comparison metrics (Ref vs ETL asserted) | 4 workers evaluated | Precision=1.0, Recall=1.0, F1=1.0 |
| `results/rq1_inference_results.csv` | Target inferred properties agreement | 3,144 inferred triples | Agreement = 100.00% |
| `results/rq1_dss_results.csv` | DSS endpoints & decision engine comparison | 144 pairs (Worker × Job) | Max error = 0.0000000000 |

---

## Experimental Protocol & Commands

### 1. One-Click Master Pipeline Execution
To execute all steps sequentially with a full summary report:
```bash
./python-service/.venv/bin/python experiments/rq1/run_all_rq1.py
```
*(Optionally use `--skip-reasoning` if reasoned models are already cached, or `--step <step_id>` to run a single step).*

### 2. Individual Step Execution
Each step can also be run independently from the `scripts/` directory:

```bash
# Step 1.5: Execute Automated ETL Pipeline
./python-service/.venv/bin/python experiments/rq1/scripts/run_rq1_etl.py

# Step 1.6: Compare Asserted Triples (Precision, Recall, F1)
./python-service/.venv/bin/python experiments/rq1/scripts/compare_asserted.py

# Step 1.8: Run Pellet Reasoner in Isolation
./python-service/.venv/bin/python experiments/rq1/scripts/run_rq1_reasoning.py

# Step 1.9: Compare Inferred Properties
./python-service/.venv/bin/python experiments/rq1/scripts/compare_inferences.py

# Step 1.10: Compare DSS Endpoints & Decision Functions
./python-service/.venv/bin/python experiments/rq1/scripts/compare_dss.py
```

### 3. Integrative Experiment (Clean Baseline Without Historical Inferences)
See [`README_NO_HIST.md`](README_NO_HIST.md) for the clean-baseline run after stripping the `364` historical worker assertions (`328` `hasSpecificCriticality` + `36` `matchedJob`) prior to ETL and Pellet reasoning:

```bash
./python-service/.venv/bin/python experiments/rq1/scripts/no_historical_inferences/run_rq1_no_historical_inferences.py
```
