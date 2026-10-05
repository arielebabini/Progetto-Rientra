"""
semantic_etl.profiles.occupational_disease.constants
────────────────────────────────────────────────────
Domain-specific namespaces, table names, and constants for the
Occupational Diseases & Health Impairments case study.
"""

from __future__ import annotations

from typing import Any

_SAFE_ANY: Any = None

try:
    from rdflib import Namespace
    _DEPS_OK = True
except ImportError:
    _DEPS_OK = False
    Namespace: Any = _SAFE_ANY

if _DEPS_OK:
    NS_OCC: Any = Namespace("http://www.semanticweb.org/ontologies/occupational-disease#")
    NS_ICF: Any = Namespace("http://www.stiima.cnr.it/ICF-exc-coreset#")
else:
    NS_OCC = NS_ICF = _SAFE_ANY

CLOSING_TAG = "</rdf:RDF>"

REQUIRED_TABLES = [
    "worker",
    "occupational_disease",
    "diagnosis",
    "disease_impairment",
]

REQUIRED_COLUMNS = {
    "worker": ["worker_id", "first_name", "surname"],
    "occupational_disease": ["disease_id", "icd10_code", "disease_name"],
    "diagnosis": ["diagnosis_id", "worker_id", "disease_id"],
    "disease_impairment": ["impairment_id", "diagnosis_id", "worker_id", "icf_code", "qualifier"],
}
