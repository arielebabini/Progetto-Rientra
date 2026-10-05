"""
semantic_etl.profiles.occupational_disease
──────────────────────────────────────────
Occupational Disease domain profile for the semantic ETL pipeline.
"""

from semantic_etl.profiles.occupational_disease.constants import (
    CLOSING_TAG,
    NS_ICF,
    NS_OCC,
    REQUIRED_COLUMNS,
    REQUIRED_TABLES,
)
from semantic_etl.profiles.occupational_disease.profile import (
    OccupationalDiseaseProfile,
)

__all__ = [
    "OccupationalDiseaseProfile",
    "NS_OCC",
    "NS_ICF",
    "CLOSING_TAG",
    "REQUIRED_TABLES",
    "REQUIRED_COLUMNS",
]
