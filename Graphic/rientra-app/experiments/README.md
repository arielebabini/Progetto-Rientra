# Rientra DSS — Experiments & Validation Suite

This directory contains the experimental setup, benchmark datasets, execution scripts, and evaluation outputs for validating the Rientra Decision Support System (DSS) across three research questions (**RQ1**, **RQ2**, **RQ3**).

---

## Directory Organization

```text
experiments/
├── README.md               # Overview and experimental protocol
├── base/                   # Baseline artifacts (frozen ontology & environment specs)
│   ├── Rientra_base.rdf    # Master frozen baseline ontology (32,962 triples)
│   └── environment.txt     # Exact versions of Python, Java, RDFLib, Owlready2, Morph-KGC, Pellet
├── rq1/                    # RQ1: Validation experiment artifacts & scripts
├── rq2/                    # RQ2: Validation experiment artifacts & scripts
├── rq3/                    # RQ3: Validation experiment artifacts & scripts
└── results/                # Aggregated outputs, logs, comparison matrices, and visualisations
```

---

## Research Questions Overview

- **RQ1**: Evaluation of reasoning accuracy and SWRL-based task suitability inference under health conditions.
- **RQ2**: Computational scalability and execution time of Pellet reasoning and R2RML materialisation across scaling instance sizes.
- **RQ3**: Real-time mutation consistency and consistency preservation during incremental worker and condition updates.

---

## Baseline Specification (Step 0.1)

- **Source File**: `python-service/Rientra.rdf`
- **Baseline Copy**: `experiments/base/Rientra_base.rdf`
- **MD5 Hash**: `9dd6a1c268ff457e2cf544a5252f3a8c`
- **Triples**: `32,962`
- **Entities**: 29 Job instances, 8 Person instances (5 R2RML materialised workers + 3 benchmark workers: Franca Neri, Paolo Bianchi, Gino Rossi) with full ICF health conditions, descriptors, and SWRL rules.

> **Isolation Guarantee**: All experiments must operate on copies or isolated graphs derived from `experiments/base/Rientra_base.rdf`. Under no circumstances should experimental test runners modify `python-service/Rientra.rdf` directly.

---

## Environment Specifications (Step 0.2)

Recorded in [`experiments/base/environment.txt`](file:///Users/arielebabini/Documents/Anno%20scolastico%2025-26%20%283%C2%B0%20Uni%29/Stage/Progetto-Rientra/Graphic/rientra-app/experiments/base/environment.txt):
- **Python**: `3.14.3`
- **Java Runtime**: `OpenJDK 25.0.2` (Homebrew build 25.0.2)
- **RDFLib**: `7.2.1`
- **Owlready2**: `0.46`
- **Morph-KGC**: `2.10.0`
- **Pellet Reasoner**: `2.3.1` (`pellet-2.3.1.jar`)
- **System**: macOS Darwin (arm64, Apple Silicon)
