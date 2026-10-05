"""
semantic_etl.profiles.occupational_disease.validator
────────────────────────────────────────────────────
Domain validation rules for Occupational Diseases & Health Impairments datasets.
"""

from __future__ import annotations

import re
import sqlite3
from typing import Any

from semantic_etl.core.models import ValidationErrorItem
from semantic_etl.profiles.occupational_disease.constants import (
    REQUIRED_COLUMNS,
    REQUIRED_TABLES,
)


def validate_dataset(
    conn: sqlite3.Connection,
    ontology_context: dict[str, Any],
    rdf_text: str,
) -> list[ValidationErrorItem]:
    """
    Rigorously validate an in-memory SQL dataset against occupational disease domain rules.
    """
    errors: list[ValidationErrorItem] = []
    cursor = conn.cursor()

    # 1. Check Tables Existence
    existing_tables = {
        row[0].lower()
        for row in cursor.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
    }

    for req_table in REQUIRED_TABLES:
        if req_table not in existing_tables:
            errors.append(ValidationErrorItem(
                category="schema",
                field=f"table:{req_table}",
                message=f"Required table '{req_table}' is missing in the SQL dataset.",
                fix_hint=f"Define the '{req_table}' table."
            ))

    if errors:
        return errors

    # 2. Check Required Columns
    for table_name, req_cols in REQUIRED_COLUMNS.items():
        actual_cols = {
            row[1].lower()
            for row in cursor.execute(f"PRAGMA table_info({table_name})").fetchall()
        }
        for req_col in req_cols:
            if req_col not in actual_cols:
                errors.append(ValidationErrorItem(
                    category="schema",
                    field=f"{table_name}.{req_col}",
                    message=f"Table '{table_name}' is missing required column '{req_col}'.",
                    fix_hint=f"Add column '{req_col}' to '{table_name}'."
                ))

    if errors:
        return errors

    # 3. Check Workers
    workers = cursor.execute("SELECT * FROM worker").fetchall()
    if not workers:
        errors.append(ValidationErrorItem(
            category="entity",
            message="The 'worker' table is empty. No workers found to import.",
            fix_hint="Insert at least one record into 'worker'."
        ))
        return errors

    valid_worker_ids = set()
    for row in workers:
        wid = str(row["worker_id"]).strip() if row["worker_id"] is not None else ""
        if not wid:
            errors.append(ValidationErrorItem(
                category="entity",
                field="worker_id",
                message="Worker record with null or empty 'worker_id'.",
                fix_hint="Ensure each worker has a unique identifier."
            ))
            continue

        if wid in valid_worker_ids:
            errors.append(ValidationErrorItem(
                category="entity",
                entity_id=wid,
                field="worker_id",
                value=wid,
                message=f"Duplicate worker ID '{wid}' found in 'worker' table.",
                fix_hint="Remove duplicate worker records."
            ))
        else:
            valid_worker_ids.add(wid)

        if not row["first_name"] or not str(row["first_name"]).strip():
            errors.append(ValidationErrorItem(
                category="entity",
                entity_id=wid,
                field="first_name",
                message=f"Missing first name for worker '{wid}'.",
                fix_hint="Specify a valid first name."
            ))
        if not row["surname"] or not str(row["surname"]).strip():
            errors.append(ValidationErrorItem(
                category="entity",
                entity_id=wid,
                field="surname",
                message=f"Missing surname for worker '{wid}'.",
                fix_hint="Specify a valid surname."
            ))

    # 4. Check Diagnoses
    diagnoses = cursor.execute("SELECT * FROM diagnosis").fetchall()
    valid_diag_ids = set()
    known_diseases = ontology_context.get("known_diseases", set())

    # Collect diseases from occupational_disease table as well
    table_diseases = {
        row[0] for row in cursor.execute("SELECT disease_id FROM occupational_disease").fetchall()
    }
    all_known_diseases = known_diseases.union(table_diseases)

    for row in diagnoses:
        did = str(row["diagnosis_id"]).strip() if row["diagnosis_id"] is not None else ""
        wid = str(row["worker_id"]).strip() if row["worker_id"] is not None else ""
        dis_id = str(row["disease_id"]).strip() if row["disease_id"] is not None else ""

        if not did:
            errors.append(ValidationErrorItem(
                category="diagnosis",
                field="diagnosis_id",
                message="Diagnosis with empty 'diagnosis_id'.",
                fix_hint="Each diagnosis requires a unique ID."
            ))
            continue
        valid_diag_ids.add(did)

        if wid not in valid_worker_ids:
            errors.append(ValidationErrorItem(
                category="integrity",
                entity_id=wid,
                field="worker_id",
                value=wid,
                message=f"Diagnosis '{did}' references non-existent worker '{wid}'.",
                fix_hint="Ensure worker_id matches a record in 'worker'."
            ))

        if all_known_diseases and dis_id not in all_known_diseases:
            errors.append(ValidationErrorItem(
                category="integrity",
                entity_id=did,
                field="disease_id",
                value=dis_id,
                message=f"Diagnosis '{did}' references unknown disease '{dis_id}'.",
                fix_hint=f"Use a declared disease ID (e.g., {list(all_known_diseases)[:3]})."
            ))

    # 5. Check Impairments
    impairments = cursor.execute("SELECT * FROM disease_impairment").fetchall()
    for row in impairments:
        iid = str(row["impairment_id"]).strip() if row["impairment_id"] is not None else ""
        did = str(row["diagnosis_id"]).strip() if row["diagnosis_id"] is not None else ""
        wid = str(row["worker_id"]).strip() if row["worker_id"] is not None else ""
        icf = str(row["icf_code"]).strip() if row["icf_code"] is not None else ""
        qual = row["qualifier"]

        if did not in valid_diag_ids:
            errors.append(ValidationErrorItem(
                category="integrity",
                entity_id=iid,
                field="diagnosis_id",
                value=did,
                message=f"Impairment '{iid}' references non-existent diagnosis '{did}'.",
                fix_hint="Ensure diagnosis_id exists in 'diagnosis'."
            ))

        if not icf:
            errors.append(ValidationErrorItem(
                category="impairment",
                entity_id=iid,
                field="icf_code",
                message=f"Empty ICF code in impairment '{iid}'.",
                fix_hint="Specify a valid ICF code."
            ))

        if qual is None:
            errors.append(ValidationErrorItem(
                category="impairment",
                entity_id=iid,
                field="qualifier",
                message=f"Missing qualifier for impairment '{iid}'.",
                fix_hint="Qualifier must be an integer between 0 and 4."
            ))
        else:
            try:
                q_int = int(qual)
                if q_int < 0 or q_int > 4:
                    errors.append(ValidationErrorItem(
                        category="impairment",
                        entity_id=iid,
                        field="qualifier",
                        value=str(qual),
                        message=f"Qualifier '{qual}' out of range [0-4] in impairment '{iid}'.",
                        fix_hint="Qualifier must be an integer between 0 and 4."
                    ))
            except (ValueError, TypeError):
                errors.append(ValidationErrorItem(
                    category="impairment",
                    entity_id=iid,
                    field="qualifier",
                    value=str(qual),
                    message=f"Non-numeric qualifier '{qual}' in impairment '{iid}'.",
                    fix_hint="Specify an integer between 0 and 4."
                ))

    return errors
