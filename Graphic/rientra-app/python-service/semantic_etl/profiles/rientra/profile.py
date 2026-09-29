"""
semantic_etl.profiles.rientra.profile
─────────────────────────────────────
Concrete domain profile implementation for Rientr@.
Inherits from BaseProfile and implements all domain-specific behaviors.
"""

from __future__ import annotations

import logging
import sqlite3
from typing import Any

from semantic_etl.core.base_profile import BaseProfile
from semantic_etl.core.models import ValidationErrorItem
from semantic_etl.core.sqlite_engine import sanitize_id
from semantic_etl.profiles.rientra.constants import CLOSING_TAG
from semantic_etl.profiles.rientra.mapping import ensure_mapping
from semantic_etl.profiles.rientra.serializer import (
    extract_known_icf,
    extract_known_jobs,
    get_existing_person_data,
    person_exists,
    remove_person_from_rdf,
    triples_to_rdfxml_blocks,
)
from semantic_etl.profiles.rientra.validator import validate_sql_dataset
from semantic_etl.profiles.rientra.views import create_views

logger = logging.getLogger(__name__)


class RientraProfile(BaseProfile):
    """
    Rientr@ Case Study Profile:
    Manages workers, health conditions (ICF Core Sets), and job evaluations.
    """

    @property
    def name(self) -> str:
        return "rientra"

    @property
    def closing_tag(self) -> str:
        return CLOSING_TAG

    def load_ontology_context(self, ontology_path: str, rdf_text: str) -> dict[str, Any]:
        """Extract valid ICF codes and declared job positions from Rientr@ ontology."""
        return {
            "known_icf": extract_known_icf(rdf_text),
            "known_jobs": extract_known_jobs(ontology_path),
        }

    def validate(
        self,
        conn: sqlite3.Connection,
        ontology_context: dict[str, Any],
        rdf_text: str,
    ) -> list[ValidationErrorItem]:
        """Run complete clinical & worker dataset pre-validation."""
        return validate_sql_dataset(
            conn=conn,
            rdf_text=rdf_text,
            known_icf=ontology_context.get("known_icf", set()),
            known_jobs=ontology_context.get("known_jobs", set()),
        )

    def ensure_mapping(self, ontology_path: str, mapping_path: str) -> None:
        """Verify or dynamically generate rientra_mapping.ttl."""
        ensure_mapping(ontology_path, mapping_path)

    def classify_entities(
        self,
        conn: sqlite3.Connection,
        ontology_context: dict[str, Any],
        rdf_text: str,
        g_existing: Any,
    ) -> tuple[list[str], list[str], list[str]]:
        """Classify workers into new, updated, or skipped (identical)."""
        new_ids: list[str] = []
        updated_ids: list[str] = []
        skipped_ids: list[str] = []

        all_persons = conn.execute("SELECT * FROM person").fetchall()
        person_cols = {col.lower() for col in all_persons[0].keys()} if all_persons else set()
        has_jobs = "job_evaluation" in {
            r[0].lower()
            for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
        }

        for row in all_persons:
            raw_pid = str(row["person_id"]).strip()
            pid = sanitize_id(raw_pid)

            fname = (row["first_name"] or "").strip()
            sname = (row["surname"] or "").strip()
            tin = (row["TIN"] or "").strip() if "tin" in person_cols and row["TIN"] is not None else ""
            city = (row["city"] or "").strip() if "city" in person_cols and row["city"] is not None else ""
            country = (row["country"] or "").strip() if "country" in person_cols and row["country"] is not None else ""
            zip_code = str(row["zip_code"]).strip() if "zip_code" in person_cols and row["zip_code"] is not None else ""
            birthday = str(row["birthday"]).strip() if "birthday" in person_cols and row["birthday"] is not None else ""

            incoming_icfs = {
                r["icf_code"]: int(r["qualifier"])
                for r in conn.execute(
                    "SELECT icf_code, qualifier FROM hc_descriptor WHERE person_id = ?",
                    (row["person_id"],),
                ).fetchall()
            }
            incoming_jobs = set()
            if has_jobs:
                incoming_jobs = {
                    r["job_id"]
                    for r in conn.execute(
                        "SELECT job_id FROM job_evaluation WHERE person_id = ?",
                        (row["person_id"],),
                    ).fetchall()
                }

            if person_exists(rdf_text, pid):
                existing = get_existing_person_data(g_existing, pid)
                is_identical = (
                    fname == existing["first_name"]
                    and sname == existing["surname"]
                    and (not tin or tin == existing["tin"])
                    and (not city or city == existing["city"])
                    and (not country or country == existing["country"])
                    and (not zip_code or zip_code == existing["zip_code"])
                    and (not birthday or birthday == existing["birthday"])
                    and incoming_icfs == existing["icfs"]
                    and incoming_jobs == existing["jobs"]
                )
                if is_identical:
                    skipped_ids.append(pid)
                else:
                    updated_ids.append(pid)
            else:
                new_ids.append(pid)

        return new_ids, updated_ids, skipped_ids

    def remove_entities_from_rdf(self, rdf_text: str, entity_ids: list[str]) -> str:
        """Purge previous XML blocks for updated workers."""
        for pid in entity_ids:
            rdf_text = remove_person_from_rdf(rdf_text, pid)
        return rdf_text

    def create_views(
        self,
        conn: sqlite3.Connection,
        ontology_context: dict[str, Any],
    ) -> tuple[int, int, int, int]:
        """Create Rientr@ auxiliary views for Morph-KGC."""
        return create_views(conn, ontology_context)

    def triples_to_rdfxml_blocks(
        self,
        materialized_graph: Any,
        entity_ids: set[str],
    ) -> list[str]:
        """Format materialized graph into Rientr@ XML NamedIndividuals."""
        return triples_to_rdfxml_blocks(materialized_graph, entity_ids)

    def extract_details(
        self,
        conn: sqlite3.Connection,
        ontology_context: dict[str, Any],
        entity_ids: list[str],
        updated_ids: list[str],
    ) -> list[dict]:
        """Generate summary details list for API response."""
        details = []
        for pid in entity_ids:
            try:
                row = conn.execute(
                    "SELECT first_name, surname FROM person WHERE person_id = ?", (pid,)
                ).fetchone()
                fullname = f"{row['first_name']} {row['surname']}" if row else pid
            except Exception:
                fullname = pid

            icfs = []
            try:
                icf_rows = conn.execute(
                    """
                    SELECT h.icf_code 
                    FROM hc_descriptor h
                    JOIN _known_icf k ON k.icf_code = h.icf_code
                    WHERE h.person_id = ?
                    """,
                    (pid,),
                ).fetchall()
                icfs = [r["icf_code"] for r in icf_rows]
            except Exception as e:
                logger.warning("[rientra.profile] Error querying imported ICFs for %s: %s", pid, e)

            jobs = []
            try:
                job_rows = conn.execute(
                    """
                    SELECT j.job_id 
                    FROM job_evaluation j
                    JOIN _known_jobs k ON k.job_id = j.job_id
                    WHERE j.person_id = ?
                    """,
                    (pid,),
                ).fetchall()
                jobs = [r["job_id"] for r in job_rows]
            except Exception as e:
                logger.warning("[rientra.profile] Error querying imported jobs for %s: %s", pid, e)

            details.append({
                "person_id": pid,
                "fullname": fullname,
                "is_updated": pid in updated_ids,
                "icfs": icfs,
                "jobs": jobs,
            })
        return details
