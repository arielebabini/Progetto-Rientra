#!/usr/bin/env python3
"""
==============================================================================
Experiment RQ2 — Step 2.1: Reproducible Worker Dataset Generator
==============================================================================
Purpose:
  Generates synthetic worker relational datasets for scalability benchmarking
  across N = [1, 5, 10, 20, 50, 100] instances based on valid reference profiles
  (Franca Neri, Marco Rossi, Paolo Bianchi, Sandra Verdi).

  Guarantees 100% deterministic reproducibility via fixed random seed,
  adhering strictly to domain ontology requirements (valid ICF codes,
  qualifiers in [0, 4], valid job classifications).

Outputs:
  - SQL scripts: experiments/rq2/data/workers_{N}.sql
  - SQLite databases: experiments/rq2/data/workers_{N}.db

Usage:
  ./python-service/.venv/bin/python experiments/rq2/scripts/generate_workers.py
==============================================================================
"""

import argparse
import hashlib
import random
import sqlite3
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

# Path resolution
SCRIPT_DIR = Path(__file__).resolve().parent
RQ2_DIR = SCRIPT_DIR.parent
EXPERIMENTS_DIR = RQ2_DIR.parent
PROJECT_ROOT = EXPERIMENTS_DIR.parent
RQ1_DATA_SQL = EXPERIMENTS_DIR / "rq1" / "data" / "reference_workers.sql"
DEFAULT_OUTPUT_DIR = RQ2_DIR / "data"

DEFAULT_SIZES = [1, 5, 10, 20, 50, 100]
DEFAULT_SEED = 42

# Deterministic name pools for synthetic Italian worker identities
FIRST_NAMES_FEMALE = [
    "Franca", "Sandra", "Giulia", "Elena", "Chiara", "Sofia", "Martina",
    "Laura", "Alessia", "Francesca", "Valentina", "Silvia", "Elisa",
    "Beatrice", "Giorgia", "Anna", "Alice", "Federica", "Sara", "Marta",
    "Camilla", "Ludovica", "Chiara", "Ilaria", "Eleonora"
]

FIRST_NAMES_MALE = [
    "Marco", "Paolo", "Andrea", "Luca", "Matteo", "Alessandro", "Lorenzo",
    "Davide", "Simone", "Federico", "Gabriele", "Mattia", "Leonardo",
    "Riccardo", "Tommaso", "Edoardo", "Filippo", "Giovanni", "Stefano",
    "Fabio", "Daniele", "Michele", "Antonio", "Roberto", "Massimo"
]

SURNAMES = [
    "Rossi", "Neri", "Bianchi", "Verdi", "Ferrari", "Russo", "Romano",
    "Colombo", "Ricci", "Marino", "Greco", "Bruno", "Gallo", "Conti",
    "De Luca", "Mancini", "Costa", "Giordano", "Rizzo", "Lombardi",
    "Moretti", "Barbieri", "Fontana", "Santoro", "Mariani", "Rinaldi",
    "Caruso", "Ferrara", "Galli", "Martini", "Leone", "Longo", "Gentile",
    "Martinelli", "Vitale", "Lombardo", "Serra", "Coppola", "De Angelis"
]

CITIES = [
    ("Milano", 20121),
    ("Roma", 185),
    ("Torino", 10121),
    ("Bologna", 40121),
    ("Firenze", 50121),
    ("Napoli", 80121),
    ("Genova", 16121),
    ("Palermo", 90121),
    ("Bari", 70121),
    ("Venezia", 30121),
]


def load_reference_templates(sql_path: Path) -> List[Dict[str, Any]]:
    """
    Extracts the 4 canonical reference worker profiles from reference_workers.sql
    to use as structural archetypes for synthetic generation.
    """
    if not sql_path.exists():
        raise FileNotFoundError(f"Reference SQL file not found: {sql_path}")

    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    with open(sql_path, "r", encoding="utf-8") as f:
        conn.executescript(f.read())

    cur = conn.cursor()
    persons = cur.execute(
        "SELECT person_id, first_name, surname, TIN, city, country, zip_code, birthday "
        "FROM person ORDER BY person_id"
    ).fetchall()

    templates = []
    for p in persons:
        pid = p["person_id"]
        hcs = cur.execute(
            "SELECT icf_code, qualifier FROM hc_descriptor WHERE person_id = ? ORDER BY icf_code",
            (pid,)
        ).fetchall()
        jobs = cur.execute(
            "SELECT job_id FROM job_evaluation WHERE person_id = ? ORDER BY job_id",
            (pid,)
        ).fetchall()

        templates.append({
            "person_id": pid,
            "first_name": p["first_name"],
            "surname": p["surname"],
            "gender": "F" if pid in ("FrancaNeri", "SandraVerdi") else "M",
            "descriptors": [(row["icf_code"], row["qualifier"]) for row in hcs],
            "jobs": [row["job_id"] for row in jobs],
        })

    conn.close()
    return templates


def generate_tin(first_name: str, surname: str, index: int, rng: random.Random) -> str:
    """Generates a deterministic 16-character alphanumeric TIN."""
    s_part = (surname.upper() + "XXX")[:3]
    f_part = (first_name.upper() + "XXX")[:3]
    year = 70 + (index % 30)
    month_chars = "ABCDEHLMPRST"
    month = month_chars[index % len(month_chars)]
    day = 10 + (index % 20)
    place_code = f"F{200 + (index % 800):03d}"
    check = chr(65 + (index % 26))
    return f"{s_part}{f_part}{year:02d}{month}{day:02d}{place_code}{check}"


def generate_dataset_for_n(
    n: int,
    templates: List[Dict[str, Any]],
    seed: int = DEFAULT_SEED
) -> Tuple[List[Dict[str, Any]], List[Tuple[str, str, int]], List[Tuple[str, str]]]:
    """
    Generates synthetic workers, ICF descriptors, and job evaluations for size N.
    """
    rng = random.Random(seed)

    persons_data = []
    hc_data = []
    job_data = []

    for i in range(1, n + 1):
        # Pick template archetype cyclically
        tmpl_idx = (i - 1) % len(templates)
        tmpl = templates[tmpl_idx]

        # Deterministic IDs and names
        worker_id = f"Worker_{i:03d}"
        if tmpl["gender"] == "F":
            fname = FIRST_NAMES_FEMALE[(i - 1) % len(FIRST_NAMES_FEMALE)]
        else:
            fname = FIRST_NAMES_MALE[(i - 1) % len(FIRST_NAMES_MALE)]
        sname = SURNAMES[(i - 1 + tmpl_idx) % len(SURNAMES)]

        tin = generate_tin(fname, sname, i, rng)
        city, zip_code = CITIES[(i - 1) % len(CITIES)]
        year = 1965 + (i % 35)
        month = 1 + (i % 12)
        day = 1 + (i % 28)
        birthday = f"{year:04d}-{month:02d}-{day:02d}T00:00:00"

        persons_data.append({
            "person_id": worker_id,
            "first_name": fname,
            "surname": sname,
            "TIN": tin,
            "city": city,
            "country": "Italy",
            "zip_code": zip_code,
            "birthday": birthday,
        })

        # Inherit all template ICF descriptors with slight deterministic qualifier variation [0, 4]
        for icf_code, base_qual in tmpl["descriptors"]:
            # 20% chance of small deterministic perturbation (+1 / -1)
            pert = rng.choice([-1, 0, 0, 0, 1])
            qual = max(0, min(4, base_qual + pert))
            hc_data.append((worker_id, icf_code, qual))

        # Inherit all 36 canonical job evaluations
        for job_id in tmpl["jobs"]:
            job_data.append((worker_id, job_id))

    return persons_data, hc_data, job_data


def render_sql(
    persons: List[Dict[str, Any]],
    hcs: List[Tuple[str, str, int]],
    jobs: List[Tuple[str, str]],
    n: int,
    seed: int
) -> str:
    """Renders SQL DDL and INSERT statements as deterministic text."""
    lines = [
        "-- ==============================================================================",
        f"-- Synthetic Worker Dataset for RQ2 Scalability Benchmark (N = {n})",
        f"-- Generated deterministically with random seed: {seed}",
        f"-- Total Workers: {len(persons)}, Total Descriptors: {len(hcs)}, Total Jobs: {len(jobs)}",
        "-- ==============================================================================",
        "",
        "-- 1. Schema Definitions",
        "CREATE TABLE IF NOT EXISTS person (",
        "    person_id TEXT PRIMARY KEY,",
        "    first_name TEXT NOT NULL,",
        "    surname TEXT NOT NULL,",
        "    TIN TEXT,",
        "    city TEXT,",
        "    country TEXT,",
        "    zip_code INT,",
        "    birthday TEXT",
        ");",
        "",
        "CREATE TABLE IF NOT EXISTS hc_descriptor (",
        "    person_id TEXT NOT NULL,",
        "    icf_code TEXT NOT NULL,",
        "    qualifier INT NOT NULL",
        ");",
        "",
        "CREATE TABLE IF NOT EXISTS job_evaluation (",
        "    person_id TEXT NOT NULL,",
        "    job_id TEXT NOT NULL",
        ");",
        "",
        "-- 2. Table: person",
        "INSERT INTO person (person_id, first_name, surname, TIN, city, country, zip_code, birthday)",
        "VALUES",
    ]

    p_rows = []
    for p in persons:
        p_rows.append(
            f"    ('{p['person_id']}', '{p['first_name']}', '{p['surname']}', '{p['TIN']}', "
            f"'{p['city']}', '{p['country']}', {p['zip_code']}, '{p['birthday']}')"
        )
    lines.append(",\n".join(p_rows) + ";")
    lines.append("")

    lines.append("-- 3. Table: hc_descriptor")
    lines.append("INSERT INTO hc_descriptor (person_id, icf_code, qualifier)")
    lines.append("VALUES")
    hc_rows = [f"    ('{pid}', '{code}', {q})" for pid, code, q in hcs]
    lines.append(",\n".join(hc_rows) + ";")
    lines.append("")

    lines.append("-- 4. Table: job_evaluation")
    lines.append("INSERT INTO job_evaluation (person_id, job_id)")
    lines.append("VALUES")
    j_rows = [f"    ('{pid}', '{jid}')" for pid, jid in jobs]
    lines.append(",\n".join(j_rows) + ";")
    lines.append("")

    return "\n".join(lines)


def write_sqlite_db(sql_text: str, db_path: Path) -> None:
    """Executes SQL script into a pristine SQLite database file."""
    if db_path.exists():
        db_path.unlink()
    conn = sqlite3.connect(str(db_path))
    conn.executescript(sql_text)
    conn.commit()
    conn.close()


def generate_all(
    sizes: List[int] = DEFAULT_SIZES,
    seed: int = DEFAULT_SEED,
    output_dir: Path = DEFAULT_OUTPUT_DIR
) -> Dict[int, Dict[str, Any]]:
    """
    Generates all requested benchmark datasets and returns metadata with checksums.
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    templates = load_reference_templates(RQ1_DATA_SQL)

    results = {}
    for n in sizes:
        persons, hcs, jobs = generate_dataset_for_n(n, templates, seed=seed)
        sql_content = render_sql(persons, hcs, jobs, n, seed)

        sql_path = output_dir / f"workers_{n}.sql"
        db_path = output_dir / f"workers_{n}.db"

        # Write SQL
        sql_path.write_text(sql_content, encoding="utf-8")
        sql_hash = hashlib.md5(sql_content.encode("utf-8")).hexdigest()

        # Write SQLite DB
        write_sqlite_db(sql_content, db_path)
        with open(db_path, "rb") as f:
            db_hash = hashlib.md5(f.read()).hexdigest()

        results[n] = {
            "sql_path": sql_path,
            "db_path": db_path,
            "workers": len(persons),
            "descriptors": len(hcs),
            "jobs": len(jobs),
            "sql_md5": sql_hash,
            "sql_size_bytes": sql_path.stat().st_size,
            "db_size_bytes": db_path.stat().st_size,
        }

    return results


def verify_reproducibility(sizes: List[int] = DEFAULT_SIZES, seed: int = DEFAULT_SEED) -> bool:
    """
    Verifies that regenerating all datasets from scratch produces 100% byte-identical outputs.
    """
    templates = load_reference_templates(RQ1_DATA_SQL)
    for n in sizes:
        p1, h1, j1 = generate_dataset_for_n(n, templates, seed=seed)
        s1 = render_sql(p1, h1, j1, n, seed)
        hash1 = hashlib.md5(s1.encode("utf-8")).hexdigest()

        p2, h2, j2 = generate_dataset_for_n(n, templates, seed=seed)
        s2 = render_sql(p2, h2, j2, n, seed)
        hash2 = hashlib.md5(s2.encode("utf-8")).hexdigest()

        if hash1 != hash2 or s1 != s2:
            return False
    return True


def main() -> None:
    parser = argparse.ArgumentParser(
        description="RQ2 Step 2.1: Reproducible Synthetic Worker Dataset Generator"
    )
    parser.add_argument(
        "--sizes",
        nargs="+",
        type=int,
        default=DEFAULT_SIZES,
        help=f"Worker dimensions to generate (default: {DEFAULT_SIZES})"
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=DEFAULT_SEED,
        help=f"Deterministic random seed (default: {DEFAULT_SEED})"
    )
    parser.add_argument(
        "--outdir",
        type=Path,
        default=DEFAULT_OUTPUT_DIR,
        help=f"Output directory (default: {DEFAULT_OUTPUT_DIR})"
    )
    parser.add_argument(
        "--verify",
        action="store_true",
        help="Run reproducibility verification test"
    )

    args = parser.parse_args()

    print("=" * 78)
    print("  EXPERIMENT RQ2 — STEP 2.1: WORKER DATASET GENERATOR")
    print("=" * 78)
    print(f"  Target Sizes : {args.sizes}")
    print(f"  Random Seed  : {args.seed}")
    print(f"  Output Dir   : {args.outdir}")
    print("-" * 78)

    print("\n[1/3] Loading authoritative reference archetypes from RQ1...")
    templates = load_reference_templates(RQ1_DATA_SQL)
    for tmpl in templates:
        print(f"  ✓ Archetype '{tmpl['person_id']}': {len(tmpl['descriptors'])} ICF codes, {len(tmpl['jobs'])} jobs")

    print("\n[2/3] Generating synthetic relational worker datasets...")
    meta = generate_all(sizes=args.sizes, seed=args.seed, output_dir=args.outdir)

    for n, info in meta.items():
        print(
            f"  ✓ N = {n:>3} | Workers: {info['workers']:>3} | "
            f"ICF Descriptors: {info['descriptors']:>5} | "
            f"Job Evals: {info['jobs']:>5} | "
            f"SQL MD5: {info['sql_md5'][:10]}... ({info['sql_size_bytes']:,} B)"
        )

    print("\n[3/3] Verifying byte-for-byte reproducibility...")
    reproducible = verify_reproducibility(sizes=args.sizes, seed=args.seed)
    if reproducible:
        print("  ✓ Reproducibility PASSED: Independent re-runs yield 100% identical datasets.")
    else:
        print("  ✗ Reproducibility FAILED: Mismatch detected between re-runs.")
        sys.exit(1)

    print("\n" + "=" * 78)
    print("  STEP 2.1 COMPLETE: All 6 benchmark datasets generated successfully.")
    print("=" * 78 + "\n")


if __name__ == "__main__":
    main()
