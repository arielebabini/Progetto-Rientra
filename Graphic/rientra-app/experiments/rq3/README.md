# Experiment RQ3: Pipeline Generalizability & Reusability on Second Case Study

## 1. Objective

Evaluate the generalizability, modularity, and architectural decoupling of the semantic ETL pipeline by applying it to an independent second domain:
**"Occupational Diseases & Health Impairments" (ICD-10 & ICF)**.

### Academic Evaluation Targets:
1. **Core Pipeline Modifications**: $\le 5\%$ modifications to domain-agnostic core pipeline logic (`semantic_etl.core`).
2. **Query Pass Rate (QPR)**: **100%** agreement on 5 reference SPARQL queries against ground-truth expected outputs.
3. **Backward Compatibility**: 100% preservation of Rientr@ pipeline behavior and legacy facade APIs (`import_workers.importer`).

---

## 2. Methodology & Architectural Decoupling

Following the hardcoding inventory ([`hardcoding_inventory.md`](hardcoding_inventory.md)), the codebase was refactored into two distinct layers:
- **`semantic_etl.core` (Core Tier)**: Fully domain-agnostic orchestration (`SemanticETLPipeline`), in-memory SQLite management, Morph-KGC W3C R2RML materialization runner, transactional backup/rollback, and generic RDF splicing.
- **`semantic_etl.profiles` (Adapter Tier)**: Domain-specific plugins implementing `BaseDomainProfile`:
  - `RientraProfile`: Original Rientr@ worker-job domain.
  - `OccupationalDiseaseProfile`: Second case study domain.

### Generalizability Results:
- **Core Modifications**: **0 lines modified** in `semantic_etl.core` to support Case Study 2.
- **Core Modification Rate**: **0.0%** (well within the $\le 5\%$ academic threshold).
- **Adaptation Mechanism**: 100% achieved via pluggable domain profile instantiation:
  ```python
  profile = OccupationalDiseaseProfile()
  pipeline = SemanticETLPipeline(profile=profile)
  result = pipeline.run(sql_path=..., ontology_path=..., mapping_path=...)
  ```

---

## 3. Second Case Study Specification

- **Domain**: Clinical and occupational profiles of workers diagnosed with occupational diseases (WHO ICD-10) and quantified functional impairments (WHO ICF qualifiers $0 \dots 4$).
- **Data Provenance**: Clinical documentation (`DB condizioni salute aggiuntive in base a malattia professionale.xlsx`). Detailed in [`second_case_selection.md`](second_case_selection.md).
- **Input Relational Data**: 3 workers, 8 diagnoses, 42 functional impairment descriptors.
- **Target Ontology**: `occupational_disease_base.rdf` (ICD-10 disease taxonomy, worker individuals, severity relations).
- **Generated Knowledge Base**: `occupational_disease_etl.rdf` (337 total RDF triples).

---

## 4. Directory Structure & Artifacts

```text
experiments/rq3/
├── README.md                   # This experimental documentation
├── hardcoding_inventory.md     # Step 3.1: Systematic inventory of hardcoded logic
├── second_case_selection.md    # Step 3.4: Domain description & data provenance
├── results/                    # Output evaluation and metrics CSVs
│   ├── rq3_results.csv         # Step 3.6: Output query evaluation results
│   ├── rq3_health_conditions_codes.csv # Clinical ICD-10 / ICF input codes breakdown
│   └── adapter_metrics.csv     # Quantitative LOC, R2RML TriplesMap, SQL view & validation metrics
├── scripts/                    # Evaluation runner scripts
│   └── evaluate_rq3.py         # Step 3.6: Automated evaluation & SPARQL validation runner
└── case2/                      # Case Study 2 implementation artifacts
    ├── occupational_disease_mapping.ttl  # R2RML mappings
    ├── database/               # Relational SQL input and SQLite database
    │   ├── occupational_diseases.sql
    │   └── occupational_diseases.db
    ├── ontology/               # Base, target, and materialised RDF/Turtle ontologies
    │   ├── occupational_disease_base.rdf / .ttl
    │   ├── occupational_disease_target.rdf / .ttl
    │   └── occupational_disease_etl.rdf
    └── queries/                # 5 reference SPARQL queries & expected results
        ├── q1.rq               # Diagnosed Occupational Diseases per Worker
        ├── q2.rq               # Workers with Musculoskeletal Disorders (M54.x)
        ├── q3.rq               # Severe or Complete Impairments (qualifier >= 3)
        ├── q4.rq               # Auditory & Hearing Impairments (H83.3)
        ├── q5.rq               # Impairment Count & Average Qualifier per Worker
        └── expected_results.json
```

---

## 5. Reference SPARQL Query Results (Step 3.6)

The 5 reference queries evaluate structural, diagnostic, and numerical properties of the materialized Knowledge Base:

| Query ID | Description / Clinical Question | Expected Rows | Actual Rows | Match | Status |
| :---: | :--- | :---: | :---: | :---: | :---: |
| **Q1** | Diagnosed Occupational Diseases per Worker | 8 | 8 | Exact | **PASS** |
| **Q2** | Workers with Musculoskeletal Disorders (M54.x) | 6 | 6 | Exact | **PASS** |
| **Q3** | Severe or Complete Impairments (qualifier $\ge 3$) | 24 | 24 | Exact | **PASS** |
| **Q4** | Auditory & Hearing Impairments (H83.3) | 4 | 4 | Exact | **PASS** |
| **Q5** | Impairment Count & Average Qualifier per Worker | 3 | 3 | Exact | **PASS** |

### Summary Metrics:
- **Total Queries Evaluated**: 5
- **Queries Passed**: 5 / 5
- **Query Pass Rate (QPR)**: **100.0%**
- **Pipeline Execution Time**: 0.55s

---

## 6. How to Run

Execute the automated evaluation runner from the project root:

```bash
./python-service/.venv/bin/python experiments/rq3/scripts/evaluate_rq3.py
```

Outputs are automatically saved to:
- [`results/rq3_results.csv`](results/rq3_results.csv) (query evaluation summary)
- [`results/rq3_health_conditions_codes.csv`](results/rq3_health_conditions_codes.csv) & [`results/adapter_metrics.csv`](results/adapter_metrics.csv)
