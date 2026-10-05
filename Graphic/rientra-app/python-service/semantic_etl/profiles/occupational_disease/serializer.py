"""
semantic_etl.profiles.occupational_disease.serializer
────────────────────────────────────────────────────
RDF/XML serialization and block formatting for the Occupational Disease profile.
"""

from __future__ import annotations

import re
from typing import Any
from xml.sax.saxutils import escape as xml_escape

from rdflib import Graph, URIRef
from rdflib.namespace import RDF, XSD

from semantic_etl.profiles.occupational_disease.constants import NS_ICF, NS_OCC


def triples_to_rdfxml_blocks(new_graph: Graph, entity_ids: set[str]) -> list[str]:
    """Convert materialized RDF graph triples into RDF/XML NamedIndividual blocks."""
    blocks: list[str] = []

    for wid in sorted(entity_ids):
        w_iri = URIRef(str(NS_OCC) + wid)

        fname = next(new_graph.objects(w_iri, NS_OCC.firstName), None)
        sname = next(new_graph.objects(w_iri, NS_OCC.surname), None)
        bday = next(new_graph.objects(w_iri, NS_OCC.birthday), None)

        diag_iris = list(new_graph.objects(w_iri, NS_OCC.hasDiagnosis))

        # 1. Impairment Blocks for each diagnosis
        for d_iri in diag_iris:
            imp_iris = list(new_graph.objects(d_iri, NS_OCC.hasImpairment))
            for i_iri in imp_iris:
                i_id = str(i_iri).split("#")[-1]
                icf_iri = next(new_graph.objects(i_iri, NS_OCC.involvesICF), None)
                qual = next(new_graph.objects(i_iri, NS_OCC.qualifier), None)
                if icf_iri is None or qual is None:
                    continue

                blocks.append(
                    f'    <owl:NamedIndividual rdf:about="{NS_OCC}{i_id}">\n'
                    f'        <rdf:type rdf:resource="{NS_OCC}Impairment"/>\n'
                    f'        <occ:involvesICF rdf:resource="{icf_iri}"/>\n'
                    f'        <occ:qualifier rdf:datatype="{XSD}integer">{qual}</occ:qualifier>\n'
                    f'    </owl:NamedIndividual>'
                )

        # 2. Diagnosis Blocks
        for d_iri in diag_iris:
            d_id = str(d_iri).split("#")[-1]
            dis_iri = next(new_graph.objects(d_iri, NS_OCC.diagnosedDisease), None)
            sev = next(new_graph.objects(d_iri, NS_OCC.severityLevel), None)

            imp_lines = "\n".join(
                f'        <occ:hasImpairment rdf:resource="{imp}"/>'
                for imp in new_graph.objects(d_iri, NS_OCC.hasImpairment)
            )

            diag_props = []
            if dis_iri:
                diag_props.append(f'        <occ:diagnosedDisease rdf:resource="{dis_iri}"/>')
            if sev:
                diag_props.append(f'        <occ:severityLevel rdf:datatype="{XSD}string">{xml_escape(str(sev))}</occ:severityLevel>')
            if imp_lines:
                diag_props.append(imp_lines)

            blocks.append(
                f'    <owl:NamedIndividual rdf:about="{NS_OCC}{d_id}">\n'
                f'        <rdf:type rdf:resource="{NS_OCC}Diagnosis"/>\n'
                + "\n".join(diag_props) + "\n"
                f'    </owl:NamedIndividual>'
            )

        # 3. Worker Block
        w_props = []
        if fname:
            w_props.append(f'        <occ:firstName rdf:datatype="{XSD}string">{xml_escape(str(fname))}</occ:firstName>')
        if sname:
            w_props.append(f'        <occ:surname rdf:datatype="{XSD}string">{xml_escape(str(sname))}</occ:surname>')
        if bday:
            w_props.append(f'        <occ:birthday rdf:datatype="{XSD}date">{xml_escape(str(bday))}</occ:birthday>')
        for d_iri in diag_iris:
            w_props.append(f'        <occ:hasDiagnosis rdf:resource="{d_iri}"/>')

        blocks.append(
            f'    <!-- Worker: {wid} -->\n'
            f'    <owl:NamedIndividual rdf:about="{NS_OCC}{wid}">\n'
            f'        <rdf:type rdf:resource="{NS_OCC}Worker"/>\n'
            + "\n".join(w_props) + "\n"
            f'    </owl:NamedIndividual>'
        )

    return blocks


def remove_entities_from_rdf(rdf_text: str, entity_ids: list[str]) -> str:
    """Remove existing RDF/XML blocks for updated workers and their associated entities."""
    for eid in entity_ids:
        rdf_text = re.sub(
            rf'\s*<owl:NamedIndividual\s+rdf:about="{re.escape(str(NS_OCC))}{re.escape(eid)}">.*?</owl:NamedIndividual>',
            '',
            rdf_text,
            flags=re.DOTALL
        )
    return rdf_text
