"""
semantic_etl.profiles.rientra.views
───────────────────────────────────
Auxiliary SQL view creation for Rientr@ R2RML materialization.
"""

from __future__ import annotations

import sqlite3
from typing import Any

from semantic_etl.profiles.rientra.constants import OPTIONAL_PERSON_COLUMNS


def create_views(
    conn: sqlite3.Connection,
    ontology_context: dict[str, Any] | set[str],
    known_jobs: set[str] | None = None,
) -> tuple[int, int, int, int]:
    """
    Create temporary tables and views required for Rientr@ R2RML mapping:
      - `_known_icf`: table of validated ICF codes from the ontology
      - `_known_jobs`: table of validated job IDs from the ontology
      - `v_desc_b`, `v_desc_d`, `v_desc_s`: ICF descriptors partitioned by chapter prefix
      - `v_hc_links`: union of all valid person-descriptor links
      - `v_job_valid`: valid person-job evaluations matching the ontology

    Returns:
      (valid_icf, skipped_icf, valid_jobs, skipped_jobs)
    """
    if isinstance(ontology_context, dict):
        known_icf = ontology_context.get("known_icf", set())
        jobs = ontology_context.get("known_jobs", set())
    else:
        known_icf = ontology_context
        jobs = known_jobs if known_jobs is not None else set()

    conn.execute("DROP TABLE IF EXISTS _known_icf")
    conn.execute("CREATE TABLE _known_icf (icf_code TEXT PRIMARY KEY)")
    conn.executemany("INSERT OR IGNORE INTO _known_icf VALUES (?)", [(c,) for c in known_icf])

    conn.execute("DROP TABLE IF EXISTS _known_jobs")
    conn.execute("CREATE TABLE _known_jobs (job_id TEXT PRIMARY KEY)")
    conn.executemany("INSERT OR IGNORE INTO _known_jobs VALUES (?)", [(j,) for j in jobs])

    # Ensure optional FOAF columns exist on person table with exact casing
    existing_person_cols = {
        row[1] for row in conn.execute("PRAGMA table_info(person)").fetchall()
    }
    for opt_col, opt_type in OPTIONAL_PERSON_COLUMNS:
        if opt_col not in existing_person_cols:
            try:
                conn.execute(f'ALTER TABLE person ADD COLUMN "{opt_col}" {opt_type}')
            except Exception:
                pass

    for view, prefix in [("v_desc_b", "b"), ("v_desc_d", "d"), ("v_desc_s", "s")]:
        conn.execute(f"DROP VIEW IF EXISTS {view}")
        conn.execute(f"""
            CREATE VIEW {view} AS
            SELECT h.person_id, h.icf_code, h.qualifier
            FROM hc_descriptor h
            JOIN _known_icf k ON k.icf_code = h.icf_code
            WHERE lower(substr(h.icf_code,1,1)) = '{prefix}'
        """)

    conn.execute("DROP VIEW IF EXISTS v_hc_links")
    conn.execute("""
        CREATE VIEW v_hc_links AS
        SELECT person_id, icf_code FROM v_desc_b
        UNION ALL SELECT person_id, icf_code FROM v_desc_d
        UNION ALL SELECT person_id, icf_code FROM v_desc_s
    """)

    try:
        conn.execute("DROP VIEW IF EXISTS v_job_valid")
        conn.execute("""
            CREATE VIEW v_job_valid AS
            SELECT j.person_id, j.job_id
            FROM job_evaluation j
            JOIN _known_jobs k ON k.job_id = j.job_id
        """)
        total_jobs = conn.execute("SELECT COUNT(*) FROM job_evaluation").fetchone()[0]
        valid_jobs = conn.execute("SELECT COUNT(*) FROM v_job_valid").fetchone()[0]
    except sqlite3.Error:
        conn.execute("DROP VIEW IF EXISTS v_job_valid")
        conn.execute("CREATE VIEW v_job_valid AS SELECT NULL AS person_id, NULL AS job_id WHERE 0")
        total_jobs, valid_jobs = 0, 0

    total_icf = conn.execute("SELECT COUNT(*) FROM hc_descriptor").fetchone()[0]
    valid_icf = conn.execute("SELECT COUNT(*) FROM v_hc_links").fetchone()[0]

    return valid_icf, total_icf - valid_icf, valid_jobs, total_jobs - valid_jobs
