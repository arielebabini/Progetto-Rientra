"""
semantic_etl.profiles.rientra.validator
───────────────────────────────────────
Domain validation rules for Rientr@ clinical and worker datasets.
"""

from __future__ import annotations

import re
import sqlite3
from typing import Any

from semantic_etl.core.models import ValidationErrorItem
from semantic_etl.core.sqlite_engine import sanitize_id
from semantic_etl.profiles.rientra.constants import (
    QUALIFIER_MAP,
    REQUIRED_HC_COLUMNS,
    REQUIRED_JOB_COLUMNS,
    REQUIRED_PERSON_COLUMNS,
)


def validate_sql_dataset(
    conn: sqlite3.Connection,
    rdf_text: str,
    known_icf: set[str],
    known_jobs: set[str],
) -> list[ValidationErrorItem]:
    """
    Rigorously validate an in-memory SQL dataset against Rientr@ domain rules:
      1. Schema & table presence (person, hc_descriptor, and optional job_evaluation).
      2. Required columns in each table.
      3. Person record validity, formatting, uniqueness, and format checks.
      4. Health condition descriptors referential integrity, qualifier range [0-4].
      5. Job evaluation referential integrity and job existence in ontology.
    """
    errors: list[ValidationErrorItem] = []
    cursor = conn.cursor()

    # 1. Check Tables Existence
    tables = {
        row[0].lower()
        for row in cursor.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
    }

    if "person" not in tables:
        errors.append(ValidationErrorItem(
            category="schema",
            field="table:person",
            message="Required table 'person' is missing in the SQL file.",
            fix_hint="Define the 'person' table with columns: person_id, first_name, surname."
        ))

    if "hc_descriptor" not in tables:
        errors.append(ValidationErrorItem(
            category="schema",
            field="table:hc_descriptor",
            message="Required table 'hc_descriptor' is missing in the SQL file.",
            fix_hint="Define the 'hc_descriptor' table with columns: person_id, icf_code, qualifier."
        ))

    if errors:
        return errors

    # 2. Check Column definitions for required tables
    person_cols = {row[1].lower() for row in cursor.execute("PRAGMA table_info(person)").fetchall()}
    for req in REQUIRED_PERSON_COLUMNS:
        if req not in person_cols:
            errors.append(ValidationErrorItem(
                category="schema",
                field=f"person.{req}",
                message=f"The 'person' table is missing required column '{req}'.",
                fix_hint=f"Add column '{req}' to the 'person' table definition."
            ))

    hc_cols = {row[1].lower() for row in cursor.execute("PRAGMA table_info(hc_descriptor)").fetchall()}
    for req in REQUIRED_HC_COLUMNS:
        if req not in hc_cols:
            errors.append(ValidationErrorItem(
                category="schema",
                field=f"hc_descriptor.{req}",
                message=f"The 'hc_descriptor' table is missing required column '{req}'.",
                fix_hint=f"Add column '{req}' to the 'hc_descriptor' table definition."
            ))

    if "job_evaluation" in tables:
        job_cols = {row[1].lower() for row in cursor.execute("PRAGMA table_info(job_evaluation)").fetchall()}
        for req in REQUIRED_JOB_COLUMNS:
            if req not in job_cols:
                errors.append(ValidationErrorItem(
                    category="schema",
                    field=f"job_evaluation.{req}",
                    message=f"The 'job_evaluation' table is missing required column '{req}'.",
                    fix_hint=f"Add column '{req}' to the 'job_evaluation' table."
                ))

    if errors:
        return errors

    # 3. Check Records in `person`
    persons = cursor.execute("SELECT * FROM person").fetchall()
    if not persons:
        errors.append(ValidationErrorItem(
            category="person",
            message="The 'person' table is empty. No workers to import.",
            fix_hint="Insert at least one record into the 'person' table."
        ))
        return errors

    seen_pids = set()
    valid_pids = set()

    for row in persons:
        pid = row["person_id"]
        fname = row["first_name"]
        sname = row["surname"]

        if pid is None or not str(pid).strip():
            errors.append(ValidationErrorItem(
                category="person",
                field="person_id",
                message="Found person record with empty or null 'person_id'.",
                fix_hint="Each person must have a non-empty unique identifier."
            ))
            continue

        raw_pid = str(pid).strip()
        sanitized_pid = sanitize_id(raw_pid)

        if not re.match(r"^[A-Za-z0-9_\-]+$", raw_pid):
            errors.append(ValidationErrorItem(
                category="person",
                entity_id=raw_pid,
                field="person_id",
                value=raw_pid,
                message=f"Identifier '{raw_pid}' contains disallowed special characters or spaces.",
                fix_hint="Use only alphanumeric characters, dashes, and underscores for person_id."
            ))

        if sanitized_pid in seen_pids:
            errors.append(ValidationErrorItem(
                category="person",
                entity_id=raw_pid,
                field="person_id",
                value=raw_pid,
                message=f"Duplicate worker ID '{raw_pid}' in the SQL file.",
                fix_hint=f"Remove or rename the duplicate record for '{raw_pid}'."
            ))
        else:
            seen_pids.add(sanitized_pid)
            valid_pids.add(sanitized_pid)

        if fname is None or not str(fname).strip():
            errors.append(ValidationErrorItem(
                category="person",
                entity_id=raw_pid,
                field="first_name",
                message=f"Missing or empty first name ('first_name') for worker '{raw_pid}'.",
                fix_hint="Specify a first name for each worker."
            ))
        if sname is None or not str(sname).strip():
            errors.append(ValidationErrorItem(
                category="person",
                entity_id=raw_pid,
                field="surname",
                message=f"Missing or empty surname ('surname') for worker '{raw_pid}'.",
                fix_hint="Specify a surname for each worker."
            ))

        if "birthday" in person_cols and row["birthday"] is not None:
            bday = str(row["birthday"]).strip()
            if bday and not re.match(r"^\d{4}-\d{2}-\d{2}(T\d{2}:\d{2}(:\d{2})?)?", bday):
                errors.append(ValidationErrorItem(
                    category="person",
                    entity_id=raw_pid,
                    field="birthday",
                    value=bday,
                    message=f"Invalid birthday format '{bday}' for worker '{raw_pid}'.",
                    fix_hint="Use standard YYYY-MM-DD or ISO dateTime format (e.g. 1985-04-12)."
                ))

    # 4. Check Records in `hc_descriptor`
    hc_rows = cursor.execute("SELECT * FROM hc_descriptor").fetchall()
    persons_with_hc = set()
    seen_person_icf = set()

    for row in hc_rows:
        h_pid = row["person_id"]
        icf = row["icf_code"]
        qual = row["qualifier"]

        h_pid_sanitized = sanitize_id(str(h_pid).strip()) if h_pid is not None else ""

        if not h_pid_sanitized or h_pid_sanitized not in valid_pids:
            errors.append(ValidationErrorItem(
                category="health_condition",
                entity_id=str(h_pid) if h_pid else "NULL",
                field="person_id",
                value=str(h_pid),
                message=f"ICF descriptor references non-existent person_id in 'person' table: '{h_pid}'.",
                fix_hint=f"Ensure '{h_pid}' exists in the 'person' table."
            ))
            continue

        persons_with_hc.add(h_pid_sanitized)

        if not icf or not str(icf).strip():
            errors.append(ValidationErrorItem(
                category="health_condition",
                entity_id=h_pid_sanitized,
                field="icf_code",
                message=f"Empty or null ICF code for worker '{h_pid_sanitized}'.",
                fix_hint="Specify a valid ICF code for each row in 'hc_descriptor'."
            ))
        else:
            icf_str = str(icf).strip()
            prefix = icf_str[0].lower() if icf_str else ""
            if prefix not in QUALIFIER_MAP:
                errors.append(ValidationErrorItem(
                    category="health_condition",
                    entity_id=h_pid_sanitized,
                    field="icf_code",
                    value=icf_str,
                    message=f"Invalid ICF prefix for '{icf_str}' (worker '{h_pid_sanitized}'). ICF codes must start with 'b' (Body Functions), 'd' (Activities & Participation) or 's' (Body Structures).",
                    fix_hint="Correct the ICF code to start with 'b', 'd', or 's'."
                ))
            elif icf_str not in known_icf:
                errors.append(ValidationErrorItem(
                    category="health_condition",
                    entity_id=h_pid_sanitized,
                    field="icf_code",
                    value=icf_str,
                    message=f"ICF code '{icf_str}' (worker '{h_pid_sanitized}') does not exist in the loaded Rientr@ ontology.",
                    fix_hint="Use only ICF codes that belong to the loaded Rientr@ ontology Core Sets."
                ))

            key = (h_pid_sanitized, icf_str)
            if key in seen_person_icf:
                errors.append(ValidationErrorItem(
                    category="health_condition",
                    entity_id=h_pid_sanitized,
                    field="icf_code",
                    value=icf_str,
                    message=f"Duplicate ICF code '{icf_str}' for worker '{h_pid_sanitized}'.",
                    fix_hint=f"Remove the duplicate '{icf_str}' row for '{h_pid_sanitized}' in 'hc_descriptor'."
                ))
            else:
                seen_person_icf.add(key)

        if qual is None:
            errors.append(ValidationErrorItem(
                category="health_condition",
                entity_id=h_pid_sanitized,
                field="qualifier",
                message=f"Null qualifier for code '{icf}' (worker '{h_pid_sanitized}').",
                fix_hint="The qualifier must be an integer between 0 and 4."
            ))
        else:
            try:
                qual_int = int(qual)
                if qual_int < 0 or qual_int > 4:
                    errors.append(ValidationErrorItem(
                        category="health_condition",
                        entity_id=h_pid_sanitized,
                        field="qualifier",
                        value=str(qual),
                        message=f"Qualifier out of range ({qual}) for code '{icf}' (worker '{h_pid_sanitized}'). Allowed values: 0 (no impairment), 1 (mild), 2 (moderate), 3 (severe), 4 (complete).",
                        fix_hint="Set qualifier to an integer value from 0 to 4."
                    ))
            except (ValueError, TypeError):
                errors.append(ValidationErrorItem(
                    category="health_condition",
                    entity_id=h_pid_sanitized,
                    field="qualifier",
                    value=str(qual),
                    message=f"Non-numeric qualifier value '{qual}' for code '{icf}' (worker '{h_pid_sanitized}').",
                    fix_hint="The qualifier must be an integer between 0 and 4."
                ))

    for pid in valid_pids:
        if pid not in persons_with_hc:
            errors.append(ValidationErrorItem(
                category="health_condition",
                entity_id=pid,
                field="hc_descriptor",
                message=f"Worker '{pid}' does not have any associated health conditions (ICF descriptors).",
                fix_hint=f"Add at least one row in 'hc_descriptor' for worker '{pid}'."
            ))

    # 5. Check Records in `job_evaluation` if present
    if "job_evaluation" in tables:
        job_rows = cursor.execute("SELECT * FROM job_evaluation").fetchall()
        seen_person_jobs = set()

        for row in job_rows:
            j_pid = row["person_id"]
            job_id = row["job_id"]

            j_pid_sanitized = sanitize_id(str(j_pid).strip()) if j_pid is not None else ""

            if not j_pid_sanitized or j_pid_sanitized not in valid_pids:
                errors.append(ValidationErrorItem(
                    category="job",
                    entity_id=str(j_pid) if j_pid else "NULL",
                    field="person_id",
                    value=str(j_pid),
                    message=f"Job evaluation references non-existent person_id in 'person' table: '{j_pid}'.",
                    fix_hint=f"Ensure '{j_pid}' is present in the 'person' table."
                ))
                continue

            if not job_id or not str(job_id).strip():
                errors.append(ValidationErrorItem(
                    category="job",
                    entity_id=j_pid_sanitized,
                    field="job_id",
                    message=f"Empty or null job_id for worker '{j_pid_sanitized}'.",
                    fix_hint="Specify a valid job_id for each job evaluation."
                ))
            else:
                job_str = str(job_id).strip()
                if job_str not in known_jobs:
                    available_sample = ", ".join(sorted(list(known_jobs))[:4])
                    errors.append(ValidationErrorItem(
                        category="job",
                        entity_id=j_pid_sanitized,
                        field="job_id",
                        value=job_str,
                        message=f"Job role '{job_str}' assigned to '{j_pid_sanitized}' does not exist in the loaded Rientr@ ontology.",
                        fix_hint=f"Use job identifiers present in the ontology (e.g. {available_sample}...). Ensure casing matches the ontology ID."
                    ))

                job_key = (j_pid_sanitized, job_str)
                if job_key in seen_person_jobs:
                    errors.append(ValidationErrorItem(
                        category="job",
                        entity_id=j_pid_sanitized,
                        field="job_id",
                        value=job_str,
                        message=f"Duplicate job evaluation '{job_str}' for worker '{j_pid_sanitized}'.",
                        fix_hint=f"Remove the duplicate assignment for '{job_str}' on '{j_pid_sanitized}' in 'job_evaluation'."
                    ))
                else:
                    seen_person_jobs.add(job_key)

    return errors
