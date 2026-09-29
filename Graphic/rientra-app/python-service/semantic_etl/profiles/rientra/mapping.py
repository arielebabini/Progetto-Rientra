"""
semantic_etl.profiles.rientra.mapping
─────────────────────────────────────
R2RML mapping generation dynamically inferred from the Rientr@ ontology.
"""

from __future__ import annotations

import logging
from pathlib import Path

from rdflib import Graph
from rdflib.namespace import OWL, RDF, RDFS, XSD

from semantic_etl.profiles.rientra.constants import (
    NS_FOAF,
    NS_HC,
    QUALIFIER_MAP,
)

logger = logging.getLogger(__name__)


def ensure_mapping(ontology_path: str, mapping_path: str) -> None:
    """Ensure rientra_mapping.ttl exists; generate it from ontology if missing."""
    mapping = Path(mapping_path)
    if mapping.exists():
        logger.info("[rientra.mapping] Mapping file exists: %s", mapping)
        return

    logger.info("[rientra.mapping] Generating mapping from ontology: %s", ontology_path)
    generate_mapping(ontology_path, mapping_path)
    logger.info("[rientra.mapping] Mapping written to: %s", mapping_path)


def generate_mapping(ontology_path: str, mapping_out: str) -> None:
    """Parse ontology and write an R2RML .ttl mapping file."""
    g = Graph()
    g.parse(ontology_path, format="xml")

    foaf_person = NS_FOAF.Person
    plain_props: dict = {}
    typed_props: dict = {}
    boolean_props: dict = {}
    xsd_plain = {str(XSD.string), str(XSD.anyURI)}

    for prop in g.subjects(RDF.type, OWL.DatatypeProperty):
        domain = next(g.objects(prop, RDFS.domain), None)
        range_ = next(g.objects(prop, RDFS.range), None)
        if str(domain) != str(foaf_person):
            continue
        prop_name = str(prop).split("#")[-1]
        range_str = str(range_) if range_ else str(XSD.string)
        if range_str == str(XSD.boolean):
            boolean_props[prop_name] = prop
        elif range_str in xsd_plain or range_ is None:
            plain_props[prop_name] = prop
        else:
            typed_props[prop_name] = (str(range_).split("#")[-1], prop)

    qualifier_props: dict = {}
    for prop in g.subjects(RDF.type, OWL.DatatypeProperty):
        domain = next(g.objects(prop, RDFS.domain), None)
        if str(domain) != str(NS_HC.HC_Descriptor):
            continue
        prop_name = str(prop).split("#")[-1]
        range_ = next(g.objects(prop, RDFS.range), None)
        qualifier_props[prop_name] = str(range_).split("#")[-1] if range_ else "integer"

    lines = []
    lines.append(f"""\
###############################################################
#  rientra_mapping.ttl  —  Rientr@ R2RML Mapping
#  GENERATED AUTOMATICALLY by semantic_etl.profiles.rientra
#  Ontologia: {Path(ontology_path).name}
#  W3C R2RML: https://www.w3.org/TR/r2rml/
###############################################################

@prefix rr:    <http://www.w3.org/ns/r2rml#> .
@prefix xsd:   <http://www.w3.org/2001/XMLSchema#> .
@prefix owl:   <http://www.w3.org/2002/07/owl#> .
@prefix foaf:  <http://www.stiima.cnr.it/FOAF-excerpt#> .
@prefix hc:    <http://www.stiima.cnr.it/RientraHC#> .
@prefix icf:   <http://www.stiima.cnr.it/ICF-exc-coreset#> .
@prefix pcb:   <http://www.stiima.cnr.it/Person-CommonBox#> .
@prefix rie:   <http://www.stiima.cnr.it/RientraOnt3Merged#> .
@prefix job:   <http://www.stiima.cnr.it/JobList#> .
@prefix rieont3: <http://www.stiima.cnr.it/RientraOnt3#> .
""")

    # MAP 1 — person → FOAF:Person
    lines.append("""\
<#PersonMap>
    rr:logicalTable [ rr:tableName "person" ] ;
    rr:subjectMap [
        rr:template "http://www.stiima.cnr.it/Person-CommonBox#{person_id}" ;
        rr:class foaf:Person ;
        rr:class owl:NamedIndividual
    ] ;
""")
    for prop_name, prop_iri in sorted(plain_props.items()):
        col = "zip_code" if prop_name == "ZIPcode" else prop_name
        lines.append(f"""\
    rr:predicateObjectMap [
        rr:predicate <{prop_iri}> ;
        rr:objectMap [ rr:column "{col}" ]
    ] ;
""")
    for prop_name, (xsd_type, prop_iri) in sorted(typed_props.items()):
        col = "zip_code" if prop_name == "ZIPcode" else prop_name
        lines.append(f"""\
    rr:predicateObjectMap [
        rr:predicate <{prop_iri}> ;
        rr:objectMap [ rr:column "{col}" ; rr:datatype xsd:{xsd_type} ]
    ] ;
""")
    for prop_name, prop_iri in sorted(boolean_props.items()):
        lines.append(f"""\
    rr:predicateObjectMap [
        rr:predicate <{prop_iri}> ;
        rr:objectMap [ rr:constant "false"^^xsd:boolean ]
    ] ;
""")
    lines.append("""\
    rr:predicateObjectMap [
        rr:predicate hc:isInHealthCondition ;
        rr:objectMap [
            rr:template "http://www.stiima.cnr.it/Person-CommonBox#HC{person_id}" ;
            rr:termType rr:IRI
        ]
    ] .

""")

    # MAP 2 — person → Health_Condition
    lines.append("""\
<#HealthConditionMap>
    rr:logicalTable [ rr:tableName "person" ] ;
    rr:subjectMap [
        rr:template "http://www.stiima.cnr.it/Person-CommonBox#HC{person_id}" ;
        rr:class hc:Health_Condition ;
        rr:class owl:NamedIndividual
    ] .

""")

    # MAP 3 — hc_descriptor → HC_Descriptor (one per ICF prefix)
    for prefix, qual_prop in sorted(QUALIFIER_MAP.items()):
        xsd_type = qualifier_props.get(qual_prop, "integer")
        lines.append(f"""\
<#DescriptorMap{prefix.upper()}>
    rr:logicalTable [ rr:tableName "v_desc_{prefix}" ] ;
    rr:subjectMap [
        rr:template "http://www.stiima.cnr.it/RientraHC#des_{{person_id}}_{{icf_code}}" ;
        rr:class hc:HC_Descriptor ;
        rr:class owl:NamedIndividual
    ] ;
    rr:predicateObjectMap [
        rr:predicate hc:involvesICFCode ;
        rr:objectMap [
            rr:template "http://www.stiima.cnr.it/ICF-exc-coreset#{{icf_code}}" ;
            rr:termType rr:IRI
        ]
    ] ;
    rr:predicateObjectMap [
        rr:predicate hc:{qual_prop} ;
        rr:objectMap [ rr:column "qualifier" ; rr:datatype xsd:{xsd_type} ]
    ] .

""")

    # MAP 4 — isDescribedBy
    lines.append("""\
<#DescriptorLinkMap>
    rr:logicalTable [ rr:tableName "v_hc_links" ] ;
    rr:subjectMap [
        rr:template "http://www.stiima.cnr.it/Person-CommonBox#HC{person_id}" ;
        rr:termType rr:IRI
    ] ;
    rr:predicateObjectMap [
        rr:predicate hc:isDescribedBy ;
        rr:objectMap [
            rr:template "http://www.stiima.cnr.it/RientraHC#des_{person_id}_{icf_code}" ;
            rr:termType rr:IRI
        ]
    ] .

""")

    # MAP 5 — job_evaluation → isEvaluatedForJob
    lines.append("""\
<#JobEvaluationMap>
    rr:logicalTable [ rr:tableName "v_job_valid" ] ;
    rr:subjectMap [
        rr:template "http://www.stiima.cnr.it/Person-CommonBox#{person_id}" ;
        rr:termType rr:IRI
    ] ;
    rr:predicateObjectMap [
        rr:predicate <http://www.stiima.cnr.it/RientraOnt3#isEvaluatedForJob> ;
        rr:objectMap [
            rr:template "http://www.stiima.cnr.it/JobList#{job_id}" ;
            rr:termType rr:IRI
        ]
    ] .
""")

    Path(mapping_out).parent.mkdir(parents=True, exist_ok=True)
    Path(mapping_out).write_text("\n".join(lines), encoding="utf-8")
