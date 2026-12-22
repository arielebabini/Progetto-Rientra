# RIENTR@ — Decision Support System (DSS) Desktop Application

An offline-first, semantic desktop application designed to support occupational physicians and clinical teams in the functional reintegration of workers with disabilities into suitable job roles. 

The system leverages the **WHO ICF** (*International Classification of Functioning, Disability and Health*) taxonomy, Description Logic ontology reasoning (**OWL DL + SWRL** via Pellet), and an automated relational-to-RDF materialization pipeline (**W3C R2RML** via Morph-KGC).

---

## 1. System Architecture

The application is architected into three decoupled, communicating layers:

```text
┌─────────────────────────────────────────────────────────────────┐
│                      Desktop Application Shell                   │
│                    (Electron Main Process & IPC)                │
└────────────────┬───────────────────────────────┬────────────────┘
                 │                               │
                 ▼                               ▼
┌───────────────────────────────────┐ ┌───────────────────────────┐
│       Presentation Layer          │ │    Semantic Microservice   │
│   React 18 + TypeScript + Vite    │ │  FastAPI + Uvicorn (:8000)│
│  - Dark/Glassmorphic UI           │ │  - Owlready2 + Pellet JVM │
│  - Interactive Radar & Gap Charts │ │  - SWRL DSS Rules         │
│  - Multi-profile Comparison       │ │  - Graph In-Memory Cache  │
└───────────────────────────────────┘ └─────────────┬─────────────┘
                                                    │
                                                    ▼
                                      ┌───────────────────────────┐
                                      │     Semantic ETL Engine   │
                                      │        (Morph-KGC)        │
                                      │  - SQLite In-Memory Loader│
                                      │  - W3C R2RML Mappings     │
                                      │  - Transactional Backup   │
                                      └───────────────────────────┘
```

1. **Presentation Layer (`src/`)**: Modern React 18 application built with TypeScript and Vite. It provides interactive dashboards for worker profile inspection, ICF functional radar charts, skill-gap analysis (GCS/AISA metrics), and batch worker SQL importing.
2. **Desktop Shell (`electron/`)**: Electron wrapper managing window lifecycles, native macOS/Windows dialogs, secure IPC channels, and automated lifecycle management of the Python background service.
3. **Semantic Microservice (`python-service/`)**: FastAPI REST service interfacing with Owlready2 and an isolated Java Virtual Machine running the Pellet 2.3.1 DL reasoner to evaluate 13 multi-hop SWRL rules for job suitability matching.
4. **Semantic ETL Engine (`semantic_etl/`)**: Domain-decoupled RDB2RDF materialization pipeline transforming relational worker databases into validated OWL Named Individuals without manual ontology editing.

---

## 2. Directory Structure

```text
rientra-app/
├── electron/               # Electron main process, preload scripts, and IPC handlers
├── src/                    # React 18 frontend components, views, hooks, and styles
├── public/                 # Static assets and icons
├── python-service/         # FastAPI semantic microservice (Owlready2 + Pellet)
│   ├── main.py             # REST endpoints (health conditions, jobs, matching, import)
│   ├── semantic_etl/       # Decoupled RDB2RDF pipeline (Core engine & domain profiles)
│   └── requirements.txt    # Python service dependencies
├── experiments/            # Academic experimental validation suite
│   ├── base/               # Frozen baseline ontologies and environment specifications
│   ├── rq1/                # RQ1: Pipeline materialisation & reasoning fidelity
│   ├── rq2/                # RQ2: Computational scalability & saturation boundary (N_max = 26)
│   ├── rq3/                # RQ3: Domain generalizability on second clinical case study
│   ├── negative_controls/  # Negative controls: controlled RDF/DSS mutation detection tests
│   ├── robustness/         # Input robustness suite (12 error categories, 100% rejection)
│   └── results/            # Aggregated experimental CSV datasets
├── package.json            # Node.js dependencies and lifecycle scripts
├── vite.config.ts          # Vite bundler configuration
└── start.sh                # Quick-start launch script
```

---

## 3. Prerequisites

- **Node.js**: `v18.0.0` or higher (v20+ recommended)
- **Python**: `3.11` to `3.14`
- **Java Runtime Environment (JRE)**: OpenJDK 11+ (required by the Pellet reasoner via Owlready2; bundled binaries are auto-detected under `python-service/jre/`)

---

## 4. Quick Start

### Option A — One-Click Launch Script (macOS / Linux)
```bash
./start.sh
```
*The script automatically verifies dependencies, initializes the local Python environment if needed, starts the Vite development server, and launches the Electron desktop app.*

### Option B — Manual Launch
```bash
# 1. Install frontend dependencies
npm install

# 2. Setup Python environment
cd python-service
python3 -m venv .venv
source .venv/bin/activate       # On Windows: .venv\Scripts\activate
pip install -r requirements.txt
cd ..

# 3. Start development environment
npm run dev
```

### Production Build
```bash
npm run build
```

---

## 5. Experimental Validation Suite

The repository includes a comprehensive, fully automated experimental suite replicating all empirical findings across the three research questions (**RQ1**, **RQ2**, **RQ3**):

```bash
# Execute RQ1 Master Pipeline (ETL materialisation, Pellet reasoning, DSS agreement)
python3 experiments/rq1/run_all_rq1.py

# Execute RQ2 Scalability Benchmarks (5 repetitions across scaling dimensions)
python3 experiments/rq2/run_all_rq2.py

# Execute RQ3 Generalizability Evaluation on Case Study 2 (5 reference SPARQL queries)
python3 experiments/rq3/scripts/evaluate_rq3.py

# Execute Input Robustness & Ontology Integrity Suite (12 mutated inputs)
python3 experiments/robustness/test_robustness.py
```

Detailed documentation and methodology protocols are available in [experiments/README.md](experiments/README.md) and inside each respective subfolder.

---

## 6. Academic & Institutional Provenance

- **Domain Ontology & Ground Truth**: Developed by the **STIIMA-CNR** (*Istituto di Sistemi e Tecnologie Industriali Intelligenti per il Manifatturiero Avanzato*) research group.
- **Decision Models**: Based on the World Health Organization (WHO) ICF model for work capacity evaluation and job demand matching.
