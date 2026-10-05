# RQ3 Step 3.4 — Selection of the Second Case Study

## 1. Domain Description and Data Provenance

As the second case study for evaluating the generalizability and reusability of the semantic pipeline core (RQ3), the following clinical-occupational dataset was selected:

**"Occupational Diseases & Health Impairments"**

### Provenance of the Reference Data
The data originates from the reference clinical document:
`DB condizioni salute aggiuntive in base a malattia professionale.xlsx`

The dataset documents the clinical and occupational profile of workers affected by specific scheduled occupational diseases (classified according to the WHO's **ICD-10** international standard), and associates with each pathology the specific functional and bodily impairments quantified using the **ICF** taxonomy (Body Functions, Activities & Participation, Body Structures) along with their corresponding severity qualifiers from 0 to 4.

---

## 2. Relational Model (Database)

The database was formalized in standard relational SQL and instantiated in SQLite format at:
- SQL File: [`experiments/rq3/case2/database/occupational_diseases.sql`](file:///Users/arielebabini/Documents/Anno%20scolastico%2025-26%20%283%C2%B0%20Uni%29/Stage/Progetto-Rientra/Graphic/rientra-app/experiments/rq3/case2/database/occupational_diseases.sql)
- SQLite Database: [`experiments/rq3/case2/database/occupational_diseases.db`](file:///Users/arielebabini/Documents/Anno%20scolastico%2025-26%20%283%C2%B0%20Uni%29/Stage/Progetto-Rientra/Graphic/rientra-app/experiments/rq3/case2/database/occupational_diseases.db)

### 2.1 Table Schema
```mermaid
erDiagram
    WORKER ||--o{ DIAGNOSIS : "has"
    OCCUPATIONAL_DISEASE ||--o{ DIAGNOSIS : "diagnosed_as"
    DIAGNOSIS ||--o{ DISEASE_IMPAIRMENT : "results_in"

    WORKER {
        string worker_id PK
        string first_name
        string surname
        date birthday
    }
    OCCUPATIONAL_DISEASE {
        string disease_id PK
        string icd10_code
        string disease_name
        string affected_system
    }
    DIAGNOSIS {
        string diagnosis_id PK
        string worker_id FK
        string disease_id FK
        string severity_level
    }
    DISEASE_IMPAIRMENT {
        string impairment_id PK
        string diagnosis_id FK
        string worker_id FK
        string icf_code
        int qualifier
    }
```

### 2.2 Data Volumetry
- **Workers (`worker`)**: 3 records
  - `W_Magalli` (Gianfranco Magalli, born 1978-10-06)
  - `W_Ionio` (Felice Ionio, born 1991-05-14)
  - `W_Fantozzi` (Pina Fantozzi, born 1985-03-15)
- **Occupational Diseases (`occupational_disease`)**: 6 records
  - `J68.4`: Chronic obstructive pulmonary disease (Respiratory)
  - `M51.2`: Lumbar disc herniation (Musculoskeletal)
  - `H83.3`: Noise-induced hearing loss (Auditory/Sensory)
  - `M90.3`: Caisson/diver osteoarthropathy (Musculoskeletal)
  - `M70.4`: Chronic bursitis (Musculoskeletal)
  - `M76.8`: Quadriceps degenerative tendinopathy (Musculoskeletal)
- **Confirmed Diagnoses (`diagnosis`)**: 8 records
- **Functional ICF Impairments (`disease_impairment`)**: 42 records with qualifiers $0 \dots 4$.

---

## 3. Reference Target Ontology

The target ontology formally models domain knowledge for occupational clinical profiles:
- **Ontology Baseline (TBox)**: [`experiments/rq3/case2/ontology/occupational_disease_base.rdf`](file:///Users/arielebabini/Documents/Anno%20scolastico%2025-26%20%283%C2%B0%20Uni%29/Stage/Progetto-Rientra/Graphic/rientra-app/experiments/rq3/case2/ontology/occupational_disease_base.rdf) (72 triples)
- **Complete Target Ontology**: [`experiments/rq3/case2/ontology/occupational_disease_target.rdf`](file:///Users/arielebabini/Documents/Anno%20scolastico%2025-26%20%283%C2%B0%20Uni%29/Stage/Progetto-Rientra/Graphic/rientra-app/experiments/rq3/case2/ontology/occupational_disease_target.rdf) / [`.ttl`](file:///Users/arielebabini/Documents/Anno%20scolastico%2025-26%20%283%C2%B0%20Uni%29/Stage/Progetto-Rientra/Graphic/rientra-app/experiments/rq3/case2/ontology/occupational_disease_target.ttl) (337 triples)

### Namespaces
- `occ`: `http://www.semanticweb.org/ontologies/occupational-disease#`
- `icf`: `http://www.stiima.cnr.it/ICF-exc-coreset#`

### Classes and Properties
- **Classes**: `occ:Worker`, `occ:OccupationalDisease`, `occ:Diagnosis`, `occ:Impairment`, `occ:ICFCode`
- **Object Properties**:
  - `occ:hasDiagnosis` (`Worker` $\to$ `Diagnosis`)
  - `occ:diagnosedDisease` (`Diagnosis` $\to$ `OccupationalDisease`)
  - `occ:hasImpairment` (`Diagnosis` $\to$ `Impairment`)
  - `occ:involvesICF` (`Impairment` $\to$ `ICFCode`)
- **Data Properties**:
  - `occ:firstName`, `occ:surname`, `occ:birthday`
  - `occ:icd10Code`, `occ:diseaseName`, `occ:affectedSystem`
  - `occ:severityLevel`, `occ:qualifier`

---

## 4. The 5 Reference SPARQL Queries and Expected Results

All queries are stored in [`experiments/rq3/case2/queries/`](file:///Users/arielebabini/Documents/Anno%20scolastico%2025-26%20%283%C2%B0%20Uni%29/Stage/Progetto-Rientra/Graphic/rientra-app/experiments/rq3/case2/queries) and the full ground truth is documented in [`expected_results.json`](file:///Users/arielebabini/Documents/Anno%20scolastico%2025-26%20%283%C2%B0%20Uni%29/Stage/Progetto-Rientra/Graphic/rientra-app/experiments/rq3/case2/queries/expected_results.json).

### Query 1 (`q1.rq`): Diagnosed Occupational Diseases per Worker
Verifies relational traversal along `Worker -> Diagnosis -> OccupationalDisease`.
- **SPARQL Query**:
```sparql
PREFIX occ: <http://www.semanticweb.org/ontologies/occupational-disease#>
SELECT ?firstName ?surname ?diseaseName ?icd10
WHERE {
    ?worker a occ:Worker ;
            occ:firstName ?firstName ;
            occ:surname ?surname ;
            occ:hasDiagnosis ?diag .
    ?diag occ:diagnosedDisease ?dis .
    ?dis occ:diseaseName ?diseaseName ;
         occ:icd10Code ?icd10 .
}
ORDER BY ?surname ?firstName ?icd10
```
- **Expected Results**: **8 records**
  1. Pina Fantozzi | Chronic bursitis | M70.4
  2. Pina Fantozzi | Quadriceps degenerative tendinopathy | M76.8
  3. Felice Ionio | Chronic bursitis | M70.4
  4. Felice Ionio | Caisson/diver osteoarthropathy | M90.3
  5. Gianfranco Magalli | Chronic bursitis | M70.4
  6. Gianfranco Magalli | Chronic obstructive pulmonary disease | J68.4
  7. Gianfranco Magalli | Lumbar disc herniation | M51.2
  8. Gianfranco Magalli | Noise-induced hearing loss | H83.3

---

### Query 2 (`q2.rq`): Workers Affected by Musculoskeletal Disorders
Filter on affected anatomical system (`affectedSystem = 'Musculoskeletal'`).
- **SPARQL Query**:
```sparql
PREFIX occ: <http://www.semanticweb.org/ontologies/occupational-disease#>
SELECT DISTINCT ?firstName ?surname ?diseaseName
WHERE {
    ?worker a occ:Worker ;
            occ:firstName ?firstName ;
            occ:surname ?surname ;
            occ:hasDiagnosis ?diag .
    ?diag occ:diagnosedDisease ?dis .
    ?dis occ:affectedSystem ?syst ;
         occ:diseaseName ?diseaseName .
    FILTER(STR(?syst) = "Musculoskeletal")
}
ORDER BY ?surname ?diseaseName
```
- **Expected Results**: **6 distinct records**
  1. Pina Fantozzi | Chronic bursitis
  2. Pina Fantozzi | Quadriceps degenerative tendinopathy
  3. Felice Ionio | Chronic bursitis
  4. Felice Ionio | Caisson/diver osteoarthropathy
  5. Gianfranco Magalli | Chronic bursitis
  6. Gianfranco Magalli | Lumbar disc herniation

---

### Query 3 (`q3.rq`): Severe or Complete Functional Impairments (Qualifier $\ge$ 3)
Numerical threshold filter on severe worker-associated impairments (`qualifier >= 3`).
- **SPARQL Query**:
```sparql
PREFIX occ: <http://www.semanticweb.org/ontologies/occupational-disease#>
SELECT ?surname ?icfCode ?qualifier
WHERE {
    ?worker a occ:Worker ;
            occ:surname ?surname ;
            occ:hasDiagnosis ?diag .
    ?diag occ:hasImpairment ?imp .
    ?imp occ:involvesICF ?icf ;
         occ:qualifier ?qualifier .
    FILTER (?qualifier >= 3)
    BIND(STRAFTER(STR(?icf), "#") AS ?icfCode)
}
ORDER BY ?surname ?icfCode
```
- **Expected Results**: **24 records** (high-impact clinical impairments).

---

### Query 4 (`q4.rq`): Sensory and Hearing Impairments from Hypoacusis (H83.3)
Targeted retrieval of specific impairments associated with a scheduled disease.
- **SPARQL Query**:
```sparql
PREFIX occ: <http://www.semanticweb.org/ontologies/occupational-disease#>
SELECT ?firstName ?surname ?icfCode ?qualifier
WHERE {
    ?worker a occ:Worker ;
            occ:firstName ?firstName ;
            occ:surname ?surname ;
            occ:hasDiagnosis ?diag .
    ?diag occ:diagnosedDisease ?dis ;
          occ:hasImpairment ?imp .
    ?dis occ:icd10Code ?icd .
    FILTER(STR(?icd) = "H83.3")
    ?imp occ:involvesICF ?icf ;
         occ:qualifier ?qualifier .
    BIND(STRAFTER(STR(?icf), "#") AS ?icfCode)
}
ORDER BY ?icfCode
```
- **Expected Results**: **4 records** (Gianfranco Magalli: `b230`, `b240`, `d310`, `d350` with qualifier 3).

---

### Query 5 (`q5.rq`): Aggregated Summary (Total Impairments and Average Qualifier)
Benchmark of analytical aggregation functions (`COUNT`, `AVG`, `GROUP BY`).
- **SPARQL Query**:
```sparql
PREFIX occ: <http://www.semanticweb.org/ontologies/occupational-disease#>
SELECT ?surname (COUNT(?imp) AS ?totalImpairments) (ROUND(AVG(?qualifier) * 100) / 100 AS ?avgQualifier)
WHERE {
    ?worker a occ:Worker ;
            occ:surname ?surname ;
            occ:hasDiagnosis ?diag .
    ?diag occ:hasImpairment ?imp .
    ?imp occ:qualifier ?qualifier .
}
GROUP BY ?surname
ORDER BY ?surname
```
- **Expected Results**: **3 records**
  1. Fantozzi: 12 impairments, average qualifier = 2.67
  2. Ionio: 11 impairments, average qualifier = 2.55
  3. Magalli: 19 impairments, average qualifier = 2.53

---

## 5. Step 3.4 Completion Status

All requirements for Step 3.4 are fully satisfied:
- [x] Relational and SQLite database available (`occupational_diseases.sql`, `occupational_diseases.db`).
- [x] Target ontology available in OWL/RDF format (`occupational_disease_base.rdf`, `occupational_disease_target.rdf`).
- [x] 5 Reference SPARQL queries verified against expected ground truth in JSON (`expected_results.json`).
