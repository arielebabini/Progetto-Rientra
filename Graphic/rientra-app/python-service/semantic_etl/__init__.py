"""
semantic_etl
────────────
Modular Semantic RDB2RDF ETL Framework.
Separates domain-agnostic orchestration (core) from domain-specific rules (profiles).
"""

from semantic_etl.core import (
    BaseProfile,
    ImportResult,
    SemanticETLPipeline,
    ValidationErrorItem,
)
from semantic_etl.profiles.occupational_disease import (
    OccupationalDiseaseProfile,
)
from semantic_etl.profiles.rientra import RientraProfile

__all__ = [
    "SemanticETLPipeline",
    "BaseProfile",
    "ImportResult",
    "ValidationErrorItem",
    "RientraProfile",
    "OccupationalDiseaseProfile",
]
