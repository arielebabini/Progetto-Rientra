"""
semantic_etl.profiles.rientra.constants
───────────────────────────────────────
Domain-specific namespaces, IRI templates, and qualifier mappings for Rientr@.
"""

from __future__ import annotations

from typing import Any

# _SAFE_ANY is used so that Pyrefly treats namespaces as Any-compatible,
# permitting dynamic property and class attribute access (e.g. NS_FOAF.first_name).
_SAFE_ANY: Any = None

try:
    from rdflib import Namespace
    _DEPS_OK = True
except ImportError:
    _DEPS_OK = False
    Namespace: Any = _SAFE_ANY

if _DEPS_OK:
    NS_FOAF: Any    = Namespace("http://www.stiima.cnr.it/FOAF-excerpt#")
    NS_HC: Any      = Namespace("http://www.stiima.cnr.it/RientraHC#")
    NS_ICF: Any     = Namespace("http://www.stiima.cnr.it/ICF-exc-coreset#")
    NS_PERSON: Any  = Namespace("http://www.stiima.cnr.it/Person-CommonBox#")
    NS_JOB: Any     = Namespace("http://www.stiima.cnr.it/JobList#")
    NS_RIEONT3: Any = Namespace("http://www.stiima.cnr.it/RientraOnt3#")
else:
    NS_FOAF = NS_HC = NS_ICF = NS_PERSON = NS_JOB = NS_RIEONT3 = _SAFE_ANY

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
