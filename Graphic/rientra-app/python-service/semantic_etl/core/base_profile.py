"""
semantic_etl.core.base_profile
──────────────────────────────
Abstract base class defining the contract for domain-specific ETL profiles.
Completely domain-agnostic with no specific schema or application references.
"""

from __future__ import annotations

import sqlite3
from abc import ABC, abstractmethod
from typing import Any, Optional

from semantic_etl.core.models import ValidationErrorItem


class BaseProfile(ABC):
    """
    Abstract interface for domain profiles.
    Encapsulates all domain-specific behavior:
      - Domain schema validation and business rules
      - Auxiliary view generation for relational-to-graph mapping
      - Dynamic R2RML mapping generation
      - Entity comparison, diffing, and XML serialization
    """

    @property
    @abstractmethod
    def name(self) -> str:
        """Unique identifier for this profile."""
        ...

    @property
    def closing_tag(self) -> str:
        """Target document closing tag marker for text splicing."""
        return "</rdf:RDF>"

    @abstractmethod
    def load_ontology_context(self, ontology_path: str, rdf_text: str) -> Any:
        """Extract domain-specific reference entities or context from the target ontology."""
        ...

    @abstractmethod
    def validate(
        self,
        conn: sqlite3.Connection,
        ontology_context: Any,
        rdf_text: str,
    ) -> list[ValidationErrorItem]:
        """Validate input dataset schema, foreign keys, and domain business constraints."""
        ...

    @abstractmethod
    def ensure_mapping(self, ontology_path: str, mapping_path: str) -> None:
        """Ensure the R2RML mapping file exists or generate it dynamically from the ontology."""
        ...

    @abstractmethod
    def classify_entities(
        self,
        conn: sqlite3.Connection,
        ontology_context: Any,
        rdf_text: str,
        g_existing: Any,
    ) -> tuple[list[str], list[str], list[str]]:
        """
        Classify incoming entities into:
          - new_ids: Entities not present in the ontology
          - updated_ids: Entities present but with modified attributes
          - skipped_ids: Entities present with identical attributes
        """
        ...

    @abstractmethod
    def remove_entities_from_rdf(self, rdf_text: str, entity_ids: list[str]) -> str:
        """Remove serialized RDF/XML blocks for existing entities to be overwritten."""
        ...

    @abstractmethod
    def create_views(
        self,
        conn: sqlite3.Connection,
        ontology_context: Any,
    ) -> tuple[int, int, int, int]:
        """
        Create domain-specific views required by R2RML mappings.
        Returns:
          (valid_records, skipped_records, valid_relations, skipped_relations)
        """
        ...

    @abstractmethod
    def triples_to_rdfxml_blocks(
        self,
        materialized_graph: Any,
        entity_ids: set[str],
    ) -> list[str]:
        """Convert materialized RDF graph triples into XML individual blocks."""
        ...

    @abstractmethod
    def extract_details(
        self,
        conn: sqlite3.Connection,
        ontology_context: Any,
        entity_ids: list[str],
        updated_ids: list[str],
    ) -> list[dict]:
        """Extract summary details for processed entities for API reporting."""
        ...
