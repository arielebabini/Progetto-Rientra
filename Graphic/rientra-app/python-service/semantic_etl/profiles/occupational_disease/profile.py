"""
semantic_etl.profiles.occupational_disease.profile
──────────────────────────────────────────────────
Concrete domain profile implementation for Occupational Diseases & Health Impairments.
Inherits from BaseProfile and implements all domain-specific behaviors.
"""

from __future__ import annotations

import logging
import sqlite3
from typing import Any

from rdflib import Graph, URIRef
from rdflib.namespace import RDF

from semantic_etl.core.base_profile import BaseProfile
from semantic_etl.core.models import ValidationErrorItem
from semantic_etl.core.sqlite_engine import sanitize_id
from semantic_etl.profiles.occupational_disease.constants import CLOSING_TAG, NS_OCC
from semantic_etl.profiles.occupational_disease.mapping import ensure_mapping
from semantic_etl.profiles.occupational_disease.serializer import (
    remove_entities_from_rdf,
    triples_to_rdfxml_blocks,
)
from semantic_etl.profiles.occupational_disease.validator import validate_dataset
from semantic_etl.profiles.occupational_disease.views import create_views

logger = logging.getLogger(__name__)


class OccupationalDiseaseProfile(BaseProfile):
    """
    Profile for Case Study 2: Occupational Diseases and Functional Impairments.
    """

    @property
    def name(self) -> str:
        return "occupational_disease"

    @property
    def closing_tag(self) -> str:
        return CLOSING_TAG

    def load_ontology_context(self, ontology_path: str, rdf_text: str) -> dict[str, Any]:
        """Extract declared occupational diseases from target ontology."""
        g = Graph()
        try:
            g.parse(ontology_path, format="xml")
            known_diseases = {
                str(s).split("#")[-1]
                for s in g.subjects(RDF.type, NS_OCC.OccupationalDisease)
            }
        except Exception:
            known_diseases = set()
        return {"known_diseases": known_diseases}

    def validate(
        self,
        conn: sqlite3.Connection,
        ontology_context: dict[str, Any],
        rdf_text: str,
    ) -> list[ValidationErrorItem]:
        """Validate input dataset schema and integrity constraints."""
        return validate_dataset(conn, ontology_context, rdf_text)

    def ensure_mapping(self, ontology_path: str, mapping_path: str) -> None:
        """Verify or dynamically generate R2RML mapping file."""
        ensure_mapping(ontology_path, mapping_path)

    def classify_entities(
        self,
        conn: sqlite3.Connection,
        ontology_context: dict[str, Any],
        rdf_text: str,
        g_existing: Any,
    ) -> tuple[list[str], list[str], list[str]]:
        """Classify incoming workers into new, updated, or skipped."""
        new_ids: list[str] = []
        updated_ids: list[str] = []
        skipped_ids: list[str] = []

        all_workers = conn.execute("SELECT * FROM worker").fetchall()

        for row in all_workers:
            wid = sanitize_id(str(row["worker_id"]))
            w_iri_str = f"{str(NS_OCC)}{wid}"

            if w_iri_str in rdf_text:
                # Check for updates or skipped
                w_uri = URIRef(w_iri_str)
                ex_fname = str(next(g_existing.objects(w_uri, NS_OCC.firstName), "") or "")
                ex_sname = str(next(g_existing.objects(w_uri, NS_OCC.surname), "") or "")
                fname = str(row["first_name"] or "").strip()
                sname = str(row["surname"] or "").strip()

                if fname == ex_fname and sname == ex_sname:
                    skipped_ids.append(wid)
                else:
                    updated_ids.append(wid)
            else:
                new_ids.append(wid)

        return new_ids, updated_ids, skipped_ids

    def remove_entities_from_rdf(self, rdf_text: str, entity_ids: list[str]) -> str:
        """Purge previous XML blocks for updated workers."""
        return remove_entities_from_rdf(rdf_text, entity_ids)

    def create_views(
        self,
        conn: sqlite3.Connection,
        ontology_context: dict[str, Any],
    ) -> tuple[int, int, int, int]:
        """Prepare data and counts for Morph-KGC."""
        return create_views(conn, ontology_context)

    def triples_to_rdfxml_blocks(
        self,
        materialized_graph: Any,
        entity_ids: set[str],
    ) -> list[str]:
        """Format materialized graph into XML NamedIndividual blocks."""
        return triples_to_rdfxml_blocks(materialized_graph, entity_ids)

    def extract_details(
        self,
        conn: sqlite3.Connection,
        ontology_context: dict[str, Any],
        entity_ids: list[str],
        updated_ids: list[str],
    ) -> list[dict]:
        """Generate summary details list for processed workers."""
        details = []
        for wid in entity_ids:
            try:
                row = conn.execute(
                    "SELECT first_name, surname FROM worker WHERE worker_id = ?", (wid,)
                ).fetchone()
                fullname = f"{row['first_name']} {row['surname']}" if row else wid
            except Exception:
                fullname = wid

            diag_rows = conn.execute(
                """
                SELECT d.disease_id, o.disease_name
                FROM diagnosis d
                JOIN occupational_disease o ON o.disease_id = d.disease_id
                WHERE d.worker_id = ?
                """,
                (wid,),
            ).fetchall()
            diseases = [f"{r['disease_id']}: {r['disease_name']}" for r in diag_rows]

            imp_rows = conn.execute(
                "SELECT icf_code, qualifier FROM disease_impairment WHERE worker_id = ?",
                (wid,),
            ).fetchall()
            impairments = [f"{r['icf_code']} (q={r['qualifier']})" for r in imp_rows]

            details.append({
                "worker_id": wid,
                "fullname": fullname,
                "is_updated": wid in updated_ids,
                "diseases": diseases,
                "impairments_count": len(impairments),
            })
        return details
