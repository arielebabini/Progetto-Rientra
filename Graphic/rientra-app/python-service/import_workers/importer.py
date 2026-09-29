"""
importer.py
───────────
Rientr@ RDB2RDF Import Pipeline — backward-compatible facade.

Refactored under RQ3 Step 3.2:
All domain-agnostic orchestration logic is now in `semantic_etl.core`,
and domain-specific definitions are encapsulated in `semantic_etl.profiles.rientra`.

This module preserves 100% API and symbol compatibility with all existing
FastAPI endpoints, background tasks, and experiment runners.
"""

from __future__ import annotations

import logging
from typing import Any, Optional

from semantic_etl.core.models import ImportResult, ValidationErrorItem
from semantic_etl.core.pipeline import SemanticETLPipeline
from semantic_etl.core.r2rml_runner import is_engine_available, run_r2rml
from semantic_etl.core.sqlite_engine import export_db_to_file, load_sql, sanitize_id
from semantic_etl.profiles.rientra import (
    CLOSING_TAG,
    NS_FOAF,
    NS_HC,
    NS_ICF,
    NS_JOB,
    NS_PERSON,
    NS_RIEONT3,
    QUALIFIER_MAP,
    RientraProfile,
)
from semantic_etl.profiles.rientra.mapping import ensure_mapping as _ensure_mapping, generate_mapping as _generate_mapping
from semantic_etl.profiles.rientra.serializer import (
    extract_known_icf as _extract_known_icf,
    extract_known_jobs as _extract_known_jobs,
    get_existing_person_data as _get_existing_person_data,
    person_exists as _person_exists,
    remove_person_from_rdf as _remove_person_from_rdf,
    triples_to_rdfxml_blocks as _triples_to_rdfxml_blocks,
)
from semantic_etl.profiles.rientra.validator import validate_sql_dataset
from semantic_etl.profiles.rientra.views import create_views as _create_views

logger = logging.getLogger(__name__)

# Module-level backward compatibility aliases
_DEPS_OK = is_engine_available()
_sanitize_id = sanitize_id
_load_sql = load_sql
_export_db_to_file = export_db_to_file
_run_r2rml = run_r2rml


def ensure_mapping(ontology_path: str, mapping_path: str) -> None:
    """Ensure rientra_mapping.ttl exists; generate it from ontology if missing."""
    _ensure_mapping(ontology_path, mapping_path)


def import_sql_dataset(
    sql_path: str,
    ontology_path: str,
    mapping_path: str,
) -> ImportResult:
    """
    Execute full RDB2RDF import pipeline for Rientr@ using SemanticETLPipeline
    and RientraProfile.
    """
    profile = RientraProfile()
    pipeline = SemanticETLPipeline(profile=profile)
    res = pipeline.run(
        sql_path=sql_path,
        ontology_path=ontology_path,
        mapping_path=mapping_path,
    )

    # Populate backward-compatible attribute aliases
    res.persons_added = res.entities_added
    res.persons_updated = res.entities_updated
    res.persons_skipped = res.entities_skipped
    res.new_person_ids = res.new_entity_ids
    res.icf_valid = res.records_valid
    res.icf_skipped = res.records_skipped
    res.jobs_valid = res.relations_valid
    res.jobs_skipped = res.relations_skipped

    return res
