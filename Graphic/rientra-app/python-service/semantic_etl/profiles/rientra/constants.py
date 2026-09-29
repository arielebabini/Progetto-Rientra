"""
semantic_etl.profiles.rientra.constants
───────────────────────────────────────
Domain-specific namespaces, IRI templates, and qualifier mappings for Rientr@.
"""

from __future__ import annotations

from typing import Any

try:
    from rdflib import Namespace
    _DEPS_OK = True
except ImportError:
    _DEPS_OK = False
    Namespace = lambda uri: uri  # type: ignore

if _DEPS_OK:
    NS_FOAF    = Namespace("http://www.stiima.cnr.it/FOAF-excerpt#")
    NS_HC      = Namespace("http://www.stiima.cnr.it/RientraHC#")
    NS_ICF     = Namespace("http://www.stiima.cnr.it/ICF-exc-coreset#")
    NS_PERSON  = Namespace("http://www.stiima.cnr.it/Person-CommonBox#")
    NS_JOB     = Namespace("http://www.stiima.cnr.it/JobList#")
    NS_RIEONT3 = Namespace("http://www.stiima.cnr.it/RientraOnt3#")
else:
    NS_FOAF = "http://www.stiima.cnr.it/FOAF-excerpt#"
    NS_HC = "http://www.stiima.cnr.it/RientraHC#"
    NS_ICF = "http://www.stiima.cnr.it/ICF-exc-coreset#"
    NS_PERSON = "http://www.stiima.cnr.it/Person-CommonBox#"
    NS_JOB = "http://www.stiima.cnr.it/JobList#"
    NS_RIEONT3 = "http://www.stiima.cnr.it/RientraOnt3#"

CLOSING_TAG = "</rdf:RDF>"
QUALIFIER_MAP = {"b": "BFqual", "d": "AP1qual", "s": "BS1qual"}

REQUIRED_PERSON_COLUMNS = ["person_id", "first_name", "surname"]
REQUIRED_HC_COLUMNS = ["person_id", "icf_code", "qualifier"]
REQUIRED_JOB_COLUMNS = ["person_id", "job_id"]
OPTIONAL_PERSON_COLUMNS = [
    ("TIN", "TEXT"),
    ("city", "TEXT"),
    ("country", "TEXT"),
    ("zip_code", "INT"),
    ("birthday", "TEXT"),
]
