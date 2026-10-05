"""
semantic_etl.profiles.occupational_disease.mapping
──────────────────────────────────────────────────
R2RML mapping generator for Occupational Diseases & Health Impairments.
"""

from __future__ import annotations

import logging
from pathlib import Path

logger = logging.getLogger(__name__)


def ensure_mapping(ontology_path: str, mapping_path: str) -> None:
    """Ensure R2RML mapping file exists; generate it dynamically if absent."""
    m_path = Path(mapping_path)
    if m_path.exists():
        logger.info("[occupational_disease.mapping] Mapping file exists: %s", m_path)
        return

    logger.info("[occupational_disease.mapping] Generating mapping: %s", m_path)
    generate_mapping(m_path)


def generate_mapping(mapping_out: Path | str) -> None:
    """Generate W3C R2RML Turtle mapping for the occupational disease domain."""
    mapping_content = """\
#################################################################
#  occupational_disease_mapping.ttl
#  W3C R2RML Mapping for Case Study 2: Occupational Diseases
#################################################################

@prefix rr:   <http://www.w3.org/ns/r2rml#> .
@prefix xsd:  <http://www.w3.org/2001/XMLSchema#> .
@prefix owl:  <http://www.w3.org/2002/07/owl#> .
@prefix occ:  <http://www.semanticweb.org/ontologies/occupational-disease#> .
@prefix icf:  <http://www.stiima.cnr.it/ICF-exc-coreset#> .

# ── 1. Worker Map ──────────────────────────────────────────────
<#WorkerMap>
    rr:logicalTable [ rr:tableName "worker" ] ;
    rr:subjectMap [
        rr:template "http://www.semanticweb.org/ontologies/occupational-disease#{worker_id}" ;
        rr:class occ:Worker ;
        rr:class owl:NamedIndividual
    ] ;
    rr:predicateObjectMap [
        rr:predicate occ:firstName ;
        rr:objectMap [ rr:column "first_name" ; rr:datatype xsd:string ]
    ] ;
    rr:predicateObjectMap [
        rr:predicate occ:surname ;
        rr:objectMap [ rr:column "surname" ; rr:datatype xsd:string ]
    ] ;
    rr:predicateObjectMap [
        rr:predicate occ:birthday ;
        rr:objectMap [ rr:column "birthday" ; rr:datatype xsd:date ]
    ] .

# ── 2. Diagnosis Map ───────────────────────────────────────────
<#DiagnosisMap>
    rr:logicalTable [ rr:tableName "diagnosis" ] ;
    rr:subjectMap [
        rr:template "http://www.semanticweb.org/ontologies/occupational-disease#{diagnosis_id}" ;
        rr:class occ:Diagnosis ;
        rr:class owl:NamedIndividual
    ] ;
    rr:predicateObjectMap [
        rr:predicate occ:diagnosedDisease ;
        rr:objectMap [
            rr:template "http://www.semanticweb.org/ontologies/occupational-disease#{disease_id}" ;
            rr:termType rr:IRI
        ]
    ] ;
    rr:predicateObjectMap [
        rr:predicate occ:severityLevel ;
        rr:objectMap [ rr:column "severity_level" ; rr:datatype xsd:string ]
    ] .

# ── 3. Worker to Diagnosis Link Map ────────────────────────────
<#WorkerDiagnosisMap>
    rr:logicalTable [ rr:tableName "diagnosis" ] ;
    rr:subjectMap [
        rr:template "http://www.semanticweb.org/ontologies/occupational-disease#{worker_id}" ;
        rr:termType rr:IRI
    ] ;
    rr:predicateObjectMap [
        rr:predicate occ:hasDiagnosis ;
        rr:objectMap [
            rr:template "http://www.semanticweb.org/ontologies/occupational-disease#{diagnosis_id}" ;
            rr:termType rr:IRI
        ]
    ] .

# ── 4. Impairment Map ──────────────────────────────────────────
<#ImpairmentMap>
    rr:logicalTable [ rr:tableName "disease_impairment" ] ;
    rr:subjectMap [
        rr:template "http://www.semanticweb.org/ontologies/occupational-disease#{impairment_id}" ;
        rr:class occ:Impairment ;
        rr:class owl:NamedIndividual
    ] ;
    rr:predicateObjectMap [
        rr:predicate occ:involvesICF ;
        rr:objectMap [
            rr:template "http://www.stiima.cnr.it/ICF-exc-coreset#{icf_code}" ;
            rr:termType rr:IRI
        ]
    ] ;
    rr:predicateObjectMap [
        rr:predicate occ:qualifier ;
        rr:objectMap [ rr:column "qualifier" ; rr:datatype xsd:integer ]
    ] .

# ── 5. Diagnosis to Impairment Link Map ─────────────────────────
<#DiagnosisImpairmentMap>
    rr:logicalTable [ rr:tableName "disease_impairment" ] ;
    rr:subjectMap [
        rr:template "http://www.semanticweb.org/ontologies/occupational-disease#{diagnosis_id}" ;
        rr:termType rr:IRI
    ] ;
    rr:predicateObjectMap [
        rr:predicate occ:hasImpairment ;
        rr:objectMap [
            rr:template "http://www.semanticweb.org/ontologies/occupational-disease#{impairment_id}" ;
            rr:termType rr:IRI
        ]
    ] .
"""
    dest = Path(mapping_out)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(mapping_content, encoding="utf-8")
