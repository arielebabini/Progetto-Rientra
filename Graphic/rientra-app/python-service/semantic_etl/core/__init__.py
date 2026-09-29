"""
semantic_etl.core
─────────────────
Domain-agnostic core pipeline components for semantic RDB2RDF ETL.
"""

from semantic_etl.core.base_profile import BaseProfile
from semantic_etl.core.models import ImportResult, ValidationErrorItem
from semantic_etl.core.pipeline import SemanticETLPipeline
from semantic_etl.core.r2rml_runner import run_r2rml, is_engine_available
from semantic_etl.core.sqlite_engine import export_db_to_file, load_sql, sanitize_id

__all__ = [
    "BaseProfile",
    "ImportResult",
    "ValidationErrorItem",
    "SemanticETLPipeline",
    "run_r2rml",
    "is_engine_available",
    "load_sql",
    "export_db_to_file",
    "sanitize_id",
]
