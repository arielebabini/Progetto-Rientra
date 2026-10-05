"""
semantic_etl.profiles
─────────────────────
Domain profiles package for semantic ETL.
"""

from semantic_etl.profiles.occupational_disease import OccupationalDiseaseProfile
from semantic_etl.profiles.rientra import RientraProfile

__all__ = ["RientraProfile", "OccupationalDiseaseProfile"]
