# Experiment 7 — Automated Input Robustness & Ontology Integrity Suite

## 1. Overview and Objective

This experiment implements the automated test suite for validating the **system robustness and input validation mechanisms** of the RDB2RDF semantic ETL pipeline.

The goal is to formally prove that:
1. **100% of malformed or invalid relational datasets are rejected** before triggering knowledge base materialization.
2. **Ontology integrity is preserved unconditionally (100% identical SHA-256 hash)**, ensuring that aborted or erroneous imports never corrupt, modify, or pollute the underlying Knowledge Graph.

---

## 2. Tested Error Taxonomy (12 Distinct Categories)

The test suite prepares 12 deliberately mutated SQL datasets covering schema, referential, domain, and data-type constraints:

| Test ID | File | Error Category | Description & Injected Defect |
| :---: | :--- | :--- | :--- |
| **ROB-01** | `01_err_unknown_icf.sql` | `health_condition` | ICF code `b9999` does not exist in loaded Rientr@ ontology Core Sets. |
| **ROB-02** | `02_err_qualifier_negative.sql` | `health_condition` | Qualifier `-1` violates valid ICF impairment range $[0, 4]$. |
| **ROB-03** | `03_err_qualifier_overflow.sql` | `health_condition` | Qualifier `5` violates valid ICF impairment range $[0, 4]$. |
| **ROB-04** | `04_err_unknown_job.sql` | `job` | Job role `JobAstronauta` does not exist in target ontology `JobList`. |
| **ROB-05** | `05_err_duplicate_person.sql` | `schema` | Duplicate primary key (`person_id = 'WorkerDuplicate'`) in SQL batch. |
| **ROB-06** | `06_err_missing_person_table.sql` | `schema` | Essential table `person` omitted from relational DDL schema. |
| **ROB-07** | `07_err_missing_required_column.sql` | `schema` | Mandatory column `surname` missing from `person` table definition. |
| **ROB-08** | `08_err_fk_orphan_icf.sql` | `health_condition` | Foreign key orphan: `hc_descriptor` references non-existent person `GhostWorker99`. |
| **ROB-09** | `09_err_fk_orphan_job.sql` | `job` | Foreign key orphan: `job_evaluation` references non-existent person `UnknownWorkerZZ`. |
| **ROB-10** | `10_err_invalid_icf_prefix.sql` | `health_condition` | Invalid ICF prefix: code `z1234` does not start with valid WHO taxonomy prefixes (`b`, `d`, `s`). |
| **ROB-11** | `11_err_worker_without_hc.sql` | `health_condition` | Referential domain rule: worker in `person` has 0 associated ICF descriptors. |
| **ROB-12** | `12_err_disallowed_id_chars.sql` | `person` | Invalid worker ID format: contains spaces/symbols disallowed for URI creation. |

---

## 3. Metrics and Evaluation Protocol

For each test scenario $i \in \{1 \dots 12\}$:
1. An isolated copy of the frozen baseline ontology (`Rientra_base.rdf`) is instantiated.
2. $\text{SHA-256}_{before}$ is computed on the ontology file.
3. The import pipeline is invoked: `SemanticETLPipeline(RientraProfile()).run(...)`.
4. Rejection is checked: $\text{Rejection}_i = (\text{error} \neq \text{None} \lor |\text{validation\_errors}| > 0)$.
5. $\text{SHA-256}_{after}$ is computed on the ontology file.
6. Integrity preservation is verified: $\text{Integrity}_i = (\text{SHA-256}_{before} == \text{SHA-256}_{after})$.

### Results Summary

| Metric | Formula | Observed Value | Academic Target | Status |
| :--- | :--- | :---: | :---: | :---: |
| **Rejection Rate** | $\frac{\text{Correctly Rejected Inputs}}{\text{Total Invalid Inputs}} \times 100$ | **100.0%** (12 / 12) | 100% | **PASSED** |
| **Ontology Integrity Rate** | $\frac{\text{Identical Pre/Post Hashes}}{\text{Total Tests}} \times 100$ | **100.0%** (12 / 12) | 100% | **PASSED** |

---

## 4. How to Reproduce

Execute the test suite from the project root:

```bash
./python-service/.venv/bin/python experiments/robustness/test_robustness.py
```

Outputs are automatically saved to:
- [`experiments/robustness/robustness_results.csv`](file:///Users/arielebabini/Documents/Anno%20scolastico%2025-26%20%283%C2%B0%20Uni%29/Stage/Progetto-Rientra/Graphic/rientra-app/experiments/robustness/robustness_results.csv)
- [`robustness_results.csv`](file:///Users/arielebabini/Documents/Anno%20scolastico%2025-26%20%283%C2%B0%20Uni%29/Stage/Progetto-Rientra/Graphic/rientra-app/robustness_results.csv)
