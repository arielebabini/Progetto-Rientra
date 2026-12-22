# Complete 13 SWRL Rules — Rientr@ Ontology

Extracted verbatim from [`experiments/base/Rientra_base.rdf`](Rientra_base.rdf) (`<swrl:Imp>` elements).

## Quick Overview Table

| Rule | Target Property | Qualifier / Score Condition | Weight / Multiplier | Active Conditions & Notes |
| :---: | :--- | :--- | :---: | :--- |
| **1** | `matchedJob(?m, ?j)` | `isEvaluatedForJob(?p, ?j)` | — | Links `Match` individual (`MAMatch`) to evaluated jobs |
| **2** | `hasSpecificCriticality(?skab, ?res)` | `AP1qual` (`d` codes) & `isImportantFor` | `× 2` | Requires `isSelected(?p, True)` **and** `selectedJob(?job, True)` |
| **3** | `hasSpecificCriticality(?skab, ?res)` | `BFqual` (`b` codes) & `isImportantFor` | `× 2` | Requires `isSelected(?p, True)` |
| **4** | `hasSpecificCriticality(?skab, ?res)` | `AP1qual` (`d` codes) & `isLessImportantFor` | `× 0` | Requires `isSelected(?p, True)` |
| **5** | `hasSpecificCriticality(?skab, ?res)` | `BFqual` (`b` codes) & `isLessImportantFor` | `× 0` | Requires `isSelected(?p, True)` **and** `selectedJob(?job, True)` |
| **6** | `hasSpecificCriticality(?skab, ?res)` | `AP1qual` (`d` codes) & `isSomewhatImportantFor` | `× 1` | Requires `isSelected(?p, True)` |
| **7** | `hasSpecificCriticality(?skab, ?res)` | `BFqual` (`b` codes) & `isSomewhatImportantFor` | `× 1` | Requires `isSelected(?p, True)` |
| **8** | `hasSpecificCriticality(?skab, ?res)` | `AP1qual` (`d` codes) & `isVeryImportantFor` | `× 3` | Requires `isSelected(?p, True)` |
| **9** | `hasSpecificCriticality(?skab, ?res)` | `BFqual` (`b` codes) & `isVeryImportantFor` | `× 3` | Requires `isSelected(?p, True)` |
| **10** | `isSomewhatImportantFor(?sa, ?j)` | `25 <= hasScore <= 49` | `× 1` | Static job–skill classification (O\*NET score) |
| **11** | `isImportantFor(?sa, ?j)` | `50 <= hasScore <= 74` | `× 2` | Static job–skill classification (O\*NET score) |
| **12** | `isVeryImportantFor(?sa, ?j)` | `hasScore >= 75` | `× 3` | Static job–skill classification (O\*NET score) |
| **13** | `isLessImportantFor(?sa, ?j)` | `hasScore <= 24` | `× 0` | Static job–skill classification (O\*NET score) |

---

## Verbatim SWRL Rules (1–13)

### Rule 1 — Job Evaluation Match Binding (`matchedJob`)
*Purpose*: Links the evaluation container (`Match`) to every job associated with a worker via `isEvaluatedForJob`.
```swrl
Person(?p) ^ Match(?m) ^ isEvaluatedForJob(?p, ?j) -> matchedJob(?m, ?j)
```

### Rule 2 — Skill Criticality: Important × Activity/Participation (`AP1qual × 2`)
*Purpose*: Computes `hasSpecificCriticality` (`qualifier × 2`) on `Skills`/`Abilities` classified as `isImportantFor` when the selected worker has an Activity/Participation (`AP1qual`) descriptor matching the skill's ICF code (also gated on `selectedJob(?job, True)`).
```swrl
ICF(?icf) ^ HC_Descriptor(?des) ^ Health_Condition(?hc) ^ isDescribedBy(?hc, ?des) ^ isTranslatedWithICFCode(?skab, ?icf) ^ selectedJob(?job, True) ^ isImportantFor(?skab, ?job) ^ isEvaluatedForJob(?p, ?job) ^ concerns(?jde, ?skab) ^ (Abilities OR Skills)(?skab) ^ isInHealthCondition(?p, ?hc) ^ requires(?job, ?jde) ^ involvesICFCode(?des, ?icf) ^ isSelected(?p, True) ^ Person(?p) ^ Job(?job) ^ Job_Descriptor(?jde) ^ swrlb:multiply(?res, ?x, 2) ^ AP1qual(?des, ?x) -> hasSpecificCriticality(?skab, ?res)
```

### Rule 3 — Skill Criticality: Important × Body Function (`BFqual × 2`)
*Purpose*: Computes `hasSpecificCriticality` (`qualifier × 2`) on `Skills`/`Abilities` classified as `isImportantFor` when the selected worker has a Body Function (`BFqual`) descriptor matching the skill's ICF code.
```swrl
ICF(?icf) ^ HC_Descriptor(?des) ^ Health_Condition(?hc) ^ isDescribedBy(?hc, ?des) ^ isTranslatedWithICFCode(?skab, ?icf) ^ isImportantFor(?skab, ?job) ^ isEvaluatedForJob(?p, ?job) ^ concerns(?jde, ?skab) ^ BFqual(?des, ?x) ^ (Abilities OR Skills)(?skab) ^ isInHealthCondition(?p, ?hc) ^ requires(?job, ?jde) ^ involvesICFCode(?des, ?icf) ^ isSelected(?p, True) ^ Person(?p) ^ Job(?job) ^ Job_Descriptor(?jde) ^ swrlb:multiply(?res, ?x, 2) -> hasSpecificCriticality(?skab, ?res)
```

### Rule 4 — Skill Criticality: Less Important × Activity/Participation (`AP1qual × 0`)
*Purpose*: Computes `hasSpecificCriticality` (`qualifier × 0 = 0`) on `Skills`/`Abilities` classified as `isLessImportantFor` for Activity/Participation (`AP1qual`) descriptors of the selected worker.
```swrl
swrlb:multiply(?res, ?x, 0) ^ ICF(?icf) ^ HC_Descriptor(?des) ^ Health_Condition(?hc) ^ isDescribedBy(?hc, ?des) ^ isTranslatedWithICFCode(?skab, ?icf) ^ isEvaluatedForJob(?p, ?job) ^ concerns(?jde, ?skab) ^ (Abilities OR Skills)(?skab) ^ isInHealthCondition(?p, ?hc) ^ requires(?job, ?jde) ^ involvesICFCode(?des, ?icf) ^ isSelected(?p, True) ^ Person(?p) ^ isLessImportantFor(?skab, ?job) ^ Job(?job) ^ Job_Descriptor(?jde) ^ AP1qual(?des, ?x) -> hasSpecificCriticality(?skab, ?res)
```

### Rule 5 — Skill Criticality: Less Important × Body Function (`BFqual × 0`)
*Purpose*: Computes `hasSpecificCriticality` (`qualifier × 0 = 0`) on `Skills`/`Abilities` classified as `isLessImportantFor` for Body Function (`BFqual`) descriptors of the selected worker (also gated on `selectedJob(?job, True)`).
```swrl
swrlb:multiply(?res, ?x, 0) ^ ICF(?icf) ^ HC_Descriptor(?des) ^ Health_Condition(?hc) ^ isDescribedBy(?hc, ?des) ^ isTranslatedWithICFCode(?skab, ?icf) ^ selectedJob(?job, True) ^ isEvaluatedForJob(?p, ?job) ^ concerns(?jde, ?skab) ^ BFqual(?des, ?x) ^ (Abilities OR Skills)(?skab) ^ isInHealthCondition(?p, ?hc) ^ requires(?job, ?jde) ^ involvesICFCode(?des, ?icf) ^ isSelected(?p, True) ^ Person(?p) ^ isLessImportantFor(?skab, ?job) ^ Job(?job) ^ Job_Descriptor(?jde) -> hasSpecificCriticality(?skab, ?res)
```

### Rule 6 — Skill Criticality: Somewhat Important × Activity/Participation (`AP1qual × 1`)
*Purpose*: Computes `hasSpecificCriticality` (`qualifier × 1`) on `Skills`/`Abilities` classified as `isSomewhatImportantFor` for Activity/Participation (`AP1qual`) descriptors of the selected worker.
```swrl
ICF(?icf) ^ HC_Descriptor(?des) ^ Health_Condition(?hc) ^ isDescribedBy(?hc, ?des) ^ isTranslatedWithICFCode(?skab, ?icf) ^ isEvaluatedForJob(?p, ?job) ^ concerns(?jde, ?skab) ^ (Abilities OR Skills)(?skab) ^ isInHealthCondition(?p, ?hc) ^ isSomewhatImportantFor(?skab, ?job) ^ requires(?job, ?jde) ^ involvesICFCode(?des, ?icf) ^ isSelected(?p, True) ^ Person(?p) ^ Job(?job) ^ Job_Descriptor(?jde) ^ AP1qual(?des, ?x) ^ swrlb:multiply(?res, ?x, 1) -> hasSpecificCriticality(?skab, ?res)
```

### Rule 7 — Skill Criticality: Somewhat Important × Body Function (`BFqual × 1`)
*Purpose*: Computes `hasSpecificCriticality` (`qualifier × 1`) on `Skills`/`Abilities` classified as `isSomewhatImportantFor` for Body Function (`BFqual`) descriptors of the selected worker.
```swrl
ICF(?icf) ^ HC_Descriptor(?des) ^ Health_Condition(?hc) ^ isDescribedBy(?hc, ?des) ^ isTranslatedWithICFCode(?skab, ?icf) ^ isEvaluatedForJob(?p, ?job) ^ concerns(?jde, ?skab) ^ BFqual(?des, ?x) ^ (Abilities OR Skills)(?skab) ^ isInHealthCondition(?p, ?hc) ^ isSomewhatImportantFor(?skab, ?job) ^ requires(?job, ?jde) ^ involvesICFCode(?des, ?icf) ^ isSelected(?p, True) ^ Person(?p) ^ Job(?job) ^ Job_Descriptor(?jde) ^ swrlb:multiply(?res, ?x, 1) -> hasSpecificCriticality(?skab, ?res)
```

### Rule 8 — Skill Criticality: Very Important × Activity/Participation (`AP1qual × 3`)
*Purpose*: Computes maximum-weight `hasSpecificCriticality` (`qualifier × 3`) on `Skills`/`Abilities` classified as `isVeryImportantFor` for Activity/Participation (`AP1qual`) descriptors of the selected worker.
```swrl
ICF(?icf) ^ HC_Descriptor(?des) ^ Health_Condition(?hc) ^ isDescribedBy(?hc, ?des) ^ isTranslatedWithICFCode(?skab, ?icf) ^ isEvaluatedForJob(?p, ?job) ^ concerns(?jde, ?skab) ^ (Abilities OR Skills)(?skab) ^ isInHealthCondition(?p, ?hc) ^ requires(?job, ?jde) ^ involvesICFCode(?des, ?icf) ^ isSelected(?p, True) ^ Person(?p) ^ Job(?job) ^ Job_Descriptor(?jde) ^ isVeryImportantFor(?skab, ?job) ^ swrlb:multiply(?res, ?x, 3) ^ AP1qual(?des, ?x) -> hasSpecificCriticality(?skab, ?res)
```

### Rule 9 — Skill Criticality: Very Important × Body Function (`BFqual × 3`)
*Purpose*: Computes maximum-weight `hasSpecificCriticality` (`qualifier × 3`) on `Skills`/`Abilities` classified as `isVeryImportantFor` for Body Function (`BFqual`) descriptors of the selected worker.
```swrl
ICF(?icf) ^ HC_Descriptor(?des) ^ Health_Condition(?hc) ^ isDescribedBy(?hc, ?des) ^ isTranslatedWithICFCode(?skab, ?icf) ^ isEvaluatedForJob(?p, ?job) ^ concerns(?jde, ?skab) ^ BFqual(?des, ?x) ^ (Abilities OR Skills)(?skab) ^ isInHealthCondition(?p, ?hc) ^ requires(?job, ?jde) ^ involvesICFCode(?des, ?icf) ^ isSelected(?p, True) ^ Person(?p) ^ Job(?job) ^ Job_Descriptor(?jde) ^ isVeryImportantFor(?skab, ?job) ^ swrlb:multiply(?res, ?x, 3) -> hasSpecificCriticality(?skab, ?res)
```

### Rule 10 — Static Job Requirement Classification: Somewhat Important (`25 ≤ score ≤ 49`)
*Purpose*: Classifies a skill/ability as `isSomewhatImportantFor` a job when its O\*NET importance score is between 25 and 49.
```swrl
Job(?j) ^ Job_Descriptor(?jd) ^ (Abilities OR Skills)(?sa) ^ concerns(?jd, ?sa) ^ requires(?j, ?jd) ^ hasScore(?jd, ?x) ^ swrlb:greaterThanOrEqual(?x, 25) ^ swrlb:lessThanOrEqual(?x, 49) -> isSomewhatImportantFor(?sa, ?j)
```

### Rule 11 — Static Job Requirement Classification: Important (`50 ≤ score ≤ 74`)
*Purpose*: Classifies a skill/ability as `isImportantFor` a job when its O\*NET importance score is between 50 and 74.
```swrl
Job(?j) ^ Job_Descriptor(?jd) ^ (Abilities OR Skills)(?sa) ^ concerns(?jd, ?sa) ^ requires(?j, ?jd) ^ hasScore(?jd, ?x) ^ swrlb:greaterThanOrEqual(?x, 50) ^ swrlb:lessThanOrEqual(?x, 74) -> isImportantFor(?sa, ?j)
```

### Rule 12 — Static Job Requirement Classification: Very Important (`score ≥ 75`)
*Purpose*: Classifies a skill/ability as `isVeryImportantFor` a job when its O\*NET importance score is 75 or higher.
```swrl
Job(?j) ^ Job_Descriptor(?jd) ^ (Abilities OR Skills)(?sa) ^ concerns(?jd, ?sa) ^ requires(?j, ?jd) ^ hasScore(?jd, ?x) ^ swrlb:greaterThanOrEqual(?x, 75) -> isVeryImportantFor(?sa, ?j)
```

### Rule 13 — Static Job Requirement Classification: Less Important (`score ≤ 24`)
*Purpose*: Classifies a skill/ability as `isLessImportantFor` a job when its O\*NET importance score is 24 or lower.
```swrl
Job(?j) ^ Job_Descriptor(?jd) ^ (Abilities OR Skills)(?sa) ^ concerns(?jd, ?sa) ^ requires(?j, ?jd) ^ hasScore(?jd, ?x) ^ swrlb:lessThanOrEqual(?x, 24) -> isLessImportantFor(?sa, ?j)
```
