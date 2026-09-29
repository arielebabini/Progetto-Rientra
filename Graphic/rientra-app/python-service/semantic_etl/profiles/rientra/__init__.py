"""
semantic_etl.profiles.rientra
─────────────────────────────
Rientr@ domain profile implementation for the semantic ETL pipeline.
"""

from semantic_etl.profiles.rientra.constants import (
    CLOSING_TAG,
    NS_FOAF,
    NS_HC,
    NS_ICF,
    NS_JOB,
    NS_PERSON,
    NS_RIEONT3,
    QUALIFIER_MAP,
)
from semantic_etl.profiles.rientra.profile import RientraProfile

__all__ = [
    "RientraProfile",
    "CLOSING_TAG",
    "QUALIFIER_MAP",
    "NS_FOAF",
    "NS_HC",
    "NS_ICF",
    "NS_PERSON",
    "NS_JOB",
    "NS_RIEONT3",
]
