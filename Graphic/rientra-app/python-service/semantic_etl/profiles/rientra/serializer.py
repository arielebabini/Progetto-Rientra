"""
semantic_etl.profiles.rientra.serializer
────────────────────────────────────────
RDF/XML serialization, individual block templating, and entity extraction for Rientr@.
"""

from __future__ import annotations

import re
from typing import Any
from xml.sax.saxutils import escape as xml_escape

from rdflib import Graph, URIRef
from rdflib.namespace import RDF, RDFS, XSD

from semantic_etl.profiles.rientra.constants import (
    NS_FOAF,
    NS_HC,
    NS_ICF,
    NS_JOB,
    NS_PERSON,
    NS_RIEONT3,
    QUALIFIER_MAP,
)


def extract_known_icf(rdf_text: str) -> set[str]:
    """Extract all valid ICF codes present in the ontology RDF text."""
    prefix = str(NS_ICF)
    return set(re.findall(rf'{re.escape(prefix)}([A-Za-z0-9_\-]+)', rdf_text))


def extract_known_jobs(ontology_path: str) -> set[str]:
    """
    Extract all valid job IDs from the Rientr@ ontology.
    Handles metaclass / punning pattern (owl:Class + rdf:type JobList#Job).
    """
    g = Graph()
    g.parse(ontology_path, format="xml")
    known: set[str] = set()

    # Pattern 1: rdf:type JobList#Job
    for entity in g.subjects(RDF.type, NS_JOB.Job):
        job_id = str(entity).split("#")[-1]
        if job_id and job_id != "Job":
            known.add(job_id)

    # Pattern 2: subClassOf JobList#Job
    for subclass in g.subjects(RDFS.subClassOf, NS_JOB.Job):
        for ind in g.subjects(RDF.type, subclass):
            job_id = str(ind).split("#")[-1]
            if job_id:
                known.add(job_id)

    # Pattern 3: any subject of a requires triple in JobList namespace
    for job in g.subjects(NS_JOB.requires, None):
        job_id = str(job).split("#")[-1]
        if job_id:
            known.add(job_id)

    return known


def person_exists(rdf_text: str, person_id: str) -> bool:
    """Check if worker already exists in ontology RDF text."""
    return f"{str(NS_PERSON)}{person_id}" in rdf_text


def remove_person_from_rdf(text: str, pid: str) -> str:
    """Remove existing Person, HealthCondition, and Descriptors RDF blocks for pid."""
    text = re.sub(
        rf'\s*<owl:NamedIndividual\s+rdf:about="{re.escape(str(NS_HC))}des_{re.escape(pid)}_[^"]+">.*?</owl:NamedIndividual>',
        '',
        text,
        flags=re.DOTALL
    )
    text = re.sub(
        rf'\s*<owl:NamedIndividual\s+rdf:about="{re.escape(str(NS_PERSON))}HC{re.escape(pid)}">.*?</owl:NamedIndividual>',
        '',
        text,
        flags=re.DOTALL
    )
    text = re.sub(
        rf'\s*(?:<!--\s*Person:\s*{re.escape(pid)}\s*-->\s*)?<owl:NamedIndividual\s+rdf:about="{re.escape(str(NS_PERSON))}{re.escape(pid)}">.*?</owl:NamedIndividual>',
        '',
        text,
        flags=re.DOTALL
    )
    return text


def get_existing_person_data(g: Graph, pid: str) -> dict[str, Any]:
    """Extract worker's current attributes from parsed ontology graph for comparison."""
    p_iri = URIRef(str(NS_PERSON) + pid)
    hc_iri = URIRef(str(NS_PERSON) + "HC" + pid)

    first_name = str(next(g.objects(p_iri, NS_FOAF.first_name), "") or "")
    surname = str(next(g.objects(p_iri, NS_FOAF.surname), "") or "")
    tin = str(next(g.objects(p_iri, NS_FOAF.TIN), "") or "")
    city = str(next(g.objects(p_iri, NS_FOAF.city), "") or "")
    country = str(next(g.objects(p_iri, NS_FOAF.country), "") or "")
    zip_code = str(next(g.objects(p_iri, NS_FOAF.ZIPcode), "") or "")
    birthday = str(next(g.objects(p_iri, NS_FOAF.birthday), "") or "")

    jobs = set()
    for _, _, j_iri in g.triples((p_iri, NS_RIEONT3.isEvaluatedForJob, None)):
        jobs.add(str(j_iri).split("#")[-1])

    icfs: dict[str, int] = {}
    for _, _, desc_iri in g.triples((hc_iri, NS_HC.isDescribedBy, None)):
        icf_iri = next(g.objects(desc_iri, NS_HC.involvesICFCode), None)
        if not icf_iri:
            continue
        icf_code = str(icf_iri).split("#")[-1]
        prefix = icf_code[0].lower() if icf_code else "b"
        qual_prop_name = QUALIFIER_MAP.get(prefix, "BFqual")
        qual_val = next(g.objects(desc_iri, getattr(NS_HC, qual_prop_name)), None)
        if qual_val is not None:
            try:
                icfs[icf_code] = int(str(qual_val))
            except Exception:
                pass

    return {
        "first_name": first_name,
        "surname": surname,
        "tin": tin,
        "city": city,
        "country": country,
        "zip_code": zip_code,
        "birthday": birthday,
        "jobs": jobs,
        "icfs": icfs,
    }


def triples_to_rdfxml_blocks(new_graph: Graph, persons_to_add: set[str]) -> list[str]:
    """Convert materialized triples into valid Rientr@ RDF/XML individual blocks."""
    is_eval = NS_RIEONT3.isEvaluatedForJob
    blocks: list[str] = []

    for person_id in sorted(persons_to_add):
        p_iri = URIRef(str(NS_PERSON) + person_id)
        hc_iri = URIRef(str(NS_PERSON) + "HC" + person_id)
        hc_frag = "HC" + person_id

        # 1. HC_Descriptor blocks
        for _, _, desc_iri in new_graph.triples((hc_iri, NS_HC.isDescribedBy, None)):
            desc_id = str(desc_iri).replace(str(NS_HC), "")
            icf_iri = next(new_graph.objects(desc_iri, NS_HC.involvesICFCode), None)
            if icf_iri is None:
                continue
            icf_code = str(icf_iri).replace(str(NS_ICF), "")
            prefix = icf_code[0].lower() if icf_code else "b"
            qual_prop = QUALIFIER_MAP.get(prefix, "BFqual")
            qual_val = next(new_graph.objects(desc_iri, getattr(NS_HC, qual_prop)), None)
            if qual_val is None:
                continue
            blocks.append(
                f'    <owl:NamedIndividual rdf:about="{NS_HC}{desc_id}">\n'
                f'        <rdf:type rdf:resource="{NS_HC}HC_Descriptor"/>\n'
                f'        <Rien3:involvesICFCode rdf:resource="{NS_ICF}{icf_code}"/>\n'
                f'        <Rien3:{qual_prop} rdf:datatype="{XSD}integer">'
                f'{qual_val}</Rien3:{qual_prop}>\n'
                f'    </owl:NamedIndividual>'
            )

        # 2. Health_Condition block
        desc_lines = "\n".join(
            f'        <Rien3:isDescribedBy rdf:resource="{d}"/>'
            for _, _, d in new_graph.triples((hc_iri, NS_HC.isDescribedBy, None))
        )
        blocks.append(
            f'    <owl:NamedIndividual rdf:about="{NS_PERSON}{hc_frag}">\n'
            f'        <rdf:type rdf:resource="{NS_HC}Health_Condition"/>\n'
            f'{desc_lines}\n'
            f'    </owl:NamedIndividual>'
        )

        # 3. Person block
        prop_lines: list[str] = []
        foaf_plain = {
            NS_FOAF.first_name: "FOAF:first_name",
            NS_FOAF.surname:    "FOAF:surname",
            NS_FOAF.TIN:        "FOAF:TIN",
            NS_FOAF.city:       "FOAF:city",
            NS_FOAF.country:    "FOAF:country",
        }
        foaf_typed = {
            NS_FOAF.birthday: ("FOAF:birthday", f"{XSD}dateTime"),
            NS_FOAF.ZIPcode:  ("FOAF:ZIPcode",  f"{XSD}int"),
        }
        for pred, tag in foaf_plain.items():
            val = next(new_graph.objects(p_iri, pred), None)
            if val:
                prop_lines.append(f'        <{tag}>{xml_escape(str(val))}</{tag}>')
        for pred, (tag, dtype) in foaf_typed.items():
            val = next(new_graph.objects(p_iri, pred), None)
            if val:
                prop_lines.append(
                    f'        <{tag} rdf:datatype="{dtype}">{xml_escape(str(val))}</{tag}>'
                )

        for _, _, job_iri in new_graph.triples((p_iri, is_eval, None)):
            prop_lines.append(
                f'        <Rien:isEvaluatedForJob rdf:resource="{job_iri}"/>'
            )
        prop_lines.append(
            f'        <Rien2:isSelected rdf:datatype="{XSD}boolean">false</Rien2:isSelected>'
        )

        blocks.append(
            f'    <!-- Person: {person_id} -->\n'
            f'    <owl:NamedIndividual rdf:about="{NS_PERSON}{person_id}">\n'
            f'        <rdf:type rdf:resource="{NS_FOAF}Person"/>\n'
            f'        <Rien3:isInHealthCondition rdf:resource="{NS_PERSON}{hc_frag}"/>\n'
            + "\n".join(prop_lines) + "\n"
            f'    </owl:NamedIndividual>'
        )

    return blocks
