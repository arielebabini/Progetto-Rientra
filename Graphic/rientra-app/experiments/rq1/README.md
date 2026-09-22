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

## Artifacts in this Directory

| File | Description | Triples / Rows | Status |
| :--- | :--- | :--- | :--- |
| [`reference_source.rdf`](file:///Users/arielebabini/Documents/Anno%20scolastico%2025-26%20%283%C2%B0%20Uni%29/Stage/Progetto-Rientra/Graphic/rientra-app/experiments/rq1/reference_source.rdf) | Stable reference ontology containing the 4 reference workers | 30,898 triples | Immutable ground truth |
| [`Rientra_base_no_reference.rdf`](file:///Users/arielebabini/Documents/Anno%20scolastico%2025-26%20%283%C2%B0%20Uni%29/Stage/Progetto-Rientra/Graphic/rientra-app/experiments/rq1/Rientra_base_no_reference.rdf) | Clean base ontology with reference workers and descriptors removed | 28,489 triples (0 worker triples) | Clean target base |
| [`reference_workers.sql`](file:///Users/arielebabini/Documents/Anno%20scolastico%2025-26%20%283%C2%B0%20Uni%29/Stage/Progetto-Rientra/Graphic/rientra-app/experiments/rq1/reference_workers.sql) | Relational SQL dataset describing the exact same 4 workers, ICF codes, qualifiers, and jobs | 4 persons, 443 ICF items, 144 job evals | Ground-truth input |
| [`run_rq1_etl.py`](file:///Users/arielebabini/Documents/Anno%20scolastico%2025-26%20%283%C2%B0%20Uni%29/Stage/Progetto-Rientra/Graphic/rientra-app/experiments/rq1/run_rq1_etl.py) | Execution script for Step 1.5 (invokes Morph-KGC and generates `Rientra_etl.rdf`) | Python script | Executed successfully |
| [`Rientra_etl.rdf`](file:///Users/arielebabini/Documents/Anno%20scolastico%2025-26%20%283%C2%B0%20Uni%29/Stage/Progetto-Rientra/Graphic/rientra-app/experiments/rq1/Rientra_etl.rdf) | Output ontology after automated materialisation | 30,900 triples | Validated |
| [`compare_asserted.py`](file:///Users/arielebabini/Documents/Anno%20scolastico%2025-26%20%283%C2%B0%20Uni%29/Stage/Progetto-Rientra/Graphic/rientra-app/experiments/rq1/compare_asserted.py) | Evaluation script comparing asserted triples between Ref and ETL | Python script | P=1.000, R=1.000, F1=1.000 |
| [`rq1_asserted_results.csv`](file:///Users/arielebabini/Documents/Anno%20scolastico%2025-26%20%283%C2%B0%20Uni%29/Stage/Progetto-Rientra/Graphic/rientra-app/experiments/rq1/rq1_asserted_results.csv) | Detailed entity-by-entity comparison metrics (Ref vs ETL) | CSV report | 100% fidelity |
| [`inference_targets.json`](file:///Users/arielebabini/Documents/Anno%20scolastico%2025-26%20%283%C2%B0%20Uni%29/Stage/Progetto-Rientra/Graphic/rientra-app/experiments/rq1/inference_targets.json) | Specification of all target properties used by the DSS decision engine | JSON specification | Verified |
| [`run_rq1_reasoning.py`](file:///Users/arielebabini/Documents/Anno%20scolastico%2025-26%20%283%C2%B0%20Uni%29/Stage/Progetto-Rientra/Graphic/rientra-app/experiments/rq1/run_rq1_reasoning.py) | Execution script running Pellet in isolated environments | Python script | Executed successfully |
| [`reference_reasoned.rdf`](file:///Users/arielebabini/Documents/Anno%20scolastico%2025-26%20%283%C2%B0%20Uni%29/Stage/Progetto-Rientra/Graphic/rientra-app/experiments/rq1/reference_reasoned.rdf) | Reasoned reference ontology | 2.8 MB | Consistent: True |
| [`etl_reasoned.rdf`](file:///Users/arielebabini/Documents/Anno%20scolastico%2025-26%20%283%C2%B0%20Uni%29/Stage/Progetto-Rientra/Graphic/rientra-app/experiments/rq1/etl_reasoned.rdf) | Reasoned ETL ontology | 2.8 MB | Consistent: True |

---

## Experimental Protocol & Commands

```bash
# Step 1.5: Execute Automated ETL Pipeline
./python-service/.venv/bin/python experiments/rq1/run_rq1_etl.py

# Step 1.6: Compare Asserted Triples (Precision, Recall, F1)
./python-service/.venv/bin/python experiments/rq1/compare_asserted.py

# Step 1.8: Run Pellet Reasoner in Isolation
./python-service/.venv/bin/python experiments/rq1/run_rq1_reasoning.py
```
