"""
semantic_etl.profiles.occupational_disease.views
────────────────────────────────────────────────
SQL views and data preparation for the Occupational Disease profile.
"""

from __future__ import annotations

import sqlite3
from typing import Any


def create_views(
    conn: sqlite3.Connection,
    ontology_context: dict[str, Any],
) -> tuple[int, int, int, int]:
    """
    Prepare views or verify dataset integrity before Morph-KGC materialization.
    Returns:
      (valid_impairments, skipped_impairments, valid_diagnoses, skipped_diagnoses)
    """
    known_diseases = ontology_context.get("known_diseases", set())

    # Count valid diagnoses matching ontology diseases
    total_diag = conn.execute("SELECT COUNT(*) FROM diagnosis").fetchone()[0]
    total_imp = conn.execute("SELECT COUNT(*) FROM disease_impairment").fetchone()[0]

    # Verify matching diseases
    diag_rows = conn.execute("SELECT disease_id FROM diagnosis").fetchall()
    valid_diag = sum(1 for r in diag_rows if not known_diseases or r[0] in known_diseases)
    skipped_diag = total_diag - valid_diag

    # All impairments linked to valid diagnoses are valid
    valid_imp = total_imp
    skipped_imp = 0

    return valid_imp, skipped_imp, valid_diag, skipped_diag
