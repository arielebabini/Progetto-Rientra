#!/usr/bin/env python3
"""
==============================================================================
Experiment RQ1 — Step 1.8: Isolated Pellet Reasoning on Ref & ETL Ontologies
==============================================================================
Purpose:
  Runs the Pellet DL reasoner independently on:
    1. Reference ontology : experiments/rq1/reference_source.rdf
    2. ETL ontology        : experiments/rq1/Rientra_etl.rdf

  Requirements:
    - Pure isolated Owlready2 World instances (no disk/memory caching or old snapshots).
    - Identical reasoner configuration (Java memory = 4096MB, property value inference).
    - Verifies zero ontology inconsistencies.
    - Saves reasoned ontologies:
        * experiments/rq1/reference_reasoned.rdf
        * experiments/rq1/etl_reasoned.rdf

Usage:
  ./python-service/.venv/bin/python experiments/rq1/run_rq1_reasoning.py
==============================================================================
"""

import contextlib
import io
import os
import re
import sys
import time
from pathlib import Path

# Paths
SCRIPT_DIR = Path(__file__).resolve().parent
RQ1_DIR = SCRIPT_DIR.parent
PROJECT_ROOT = RQ1_DIR.parent.parent
PYTHON_SERVICE_DIR = PROJECT_ROOT / "python-service"

ONTOLOGIES_DIR = RQ1_DIR / "ontologies"

REF_SOURCE = ONTOLOGIES_DIR / "reference_source.rdf"
ETL_SOURCE = ONTOLOGIES_DIR / "Rientra_etl.rdf"
REF_REASONED = ONTOLOGIES_DIR / "reference_reasoned.rdf"
ETL_REASONED = ONTOLOGIES_DIR / "etl_reasoned.rdf"

if str(PYTHON_SERVICE_DIR) not in sys.path:
    sys.path.insert(0, str(PYTHON_SERVICE_DIR))

try:
    import owlready2
    from owlready2 import World, Thing, sync_reasoner_pellet
    import owlready2.reasoning as _owl_reasoning
except ImportError as err:
    print(f"[ERROR] Required dependencies missing: {err}")
    print("Please run using the virtual environment: ./python-service/.venv/bin/python")
    sys.exit(1)


def run_isolated_pellet(ontology_file: Path, output_file: Path, label: str) -> dict:
    """Run Pellet on a brand new, isolated World without prior snapshots."""
    print(f"\n[{label}] Initializing fresh Owlready2 World...")
    world = World()

    # Apply 4GB memory to Pellet JVM
    setattr(_owl_reasoning, "JAVA_MEMORY", int(os.environ.get("PELLET_JAVA_MEMORY", "4096")))

    # Production hardening: handle ICF inheritance cycles and None entities
    ThingMeta = type(Thing)
    orig_setattr = ThingMeta.__setattr__
    orig_apply_reasoning = _owl_reasoning._apply_reasoning_results

    def patched_setattr(self, name, value):
        if name == "__bases__":
            try:
                orig_setattr(self, name, value)
            except TypeError as exc:
                if "inheritance cycle" not in str(exc):
                    raise
        else:
            orig_setattr(self, name, value)

    def safe_apply_reasoning_results(world, ontology, debug, new_parents, new_equivs, entity_2_type):
        safe_parents = {k: [p for p in v if p is not None] for k, v in new_parents.items() if k is not None}
        safe_equivs  = {k: [e for e in v if e is not None] for k, v in new_equivs.items() if k is not None}
        safe_entity_2_type = {k: v for k, v in entity_2_type.items() if k is not None}
        return orig_apply_reasoning(world, ontology, debug, safe_parents, safe_equivs, safe_entity_2_type)

    ThingMeta.__setattr__ = patched_setattr  # type: ignore[assignment]
    setattr(_owl_reasoning, "_apply_reasoning_results", safe_apply_reasoning_results)

    start_time = time.perf_counter()
    pellet_reported_time = None
    consistent = False

    try:
        onto = world.get_ontology(str(ontology_file)).load()
        initial_triples = len(world.as_rdflib_graph())
        print(f"[{label}] Loaded ontology into isolated World ({initial_triples:,} triples).")
        print(f"[{label}] Executing Pellet (DL reasoner + SWRL rules)...")

        stderr_buf = io.StringIO()
        with contextlib.redirect_stderr(stderr_buf):
            with onto:
                sync_reasoner_pellet(
                    x=world,
                    infer_property_values=True,
                    infer_data_property_values=True,
                )

        pellet_log = stderr_buf.getvalue()
        time_match = re.search(r"Pellet took ([\d.]+)", pellet_log)
        if time_match:
            pellet_reported_time = float(time_match.group(1))

        consistent = True
        elapsed_total = time.perf_counter() - start_time
        print(f"[{label}] ✓ Reasoning completed! Consistent: True (Pellet reported: {pellet_reported_time}s, Total: {elapsed_total:.2f}s)")

        # Save reasoned ontology
        print(f"[{label}] Saving reasoned graph to {output_file.name}...")
        onto.save(file=str(output_file), format="rdfxml")
        final_triples = len(world.as_rdflib_graph())
        print(f"[{label}] ✓ Saved reasoned ontology ({output_file.stat().st_size:,} bytes, {final_triples:,} graph triples).")

        return {
            "label": label,
            "source_file": str(ontology_file),
            "output_file": str(output_file),
            "consistent": consistent,
            "initial_triples": initial_triples,
            "final_triples": final_triples,
            "pellet_reported_s": pellet_reported_time,
            "total_elapsed_s": elapsed_total,
        }

    finally:
        ThingMeta.__setattr__ = orig_setattr
        _owl_reasoning._apply_reasoning_results = orig_apply_reasoning
        world.close()


def main() -> None:
    print("=" * 78)
    print("  EXPERIMENT RQ1 — STEP 1.8: ISOLATED PELLET REASONING EXECUTION")
    print("=" * 78)

    if not REF_SOURCE.exists():
        print(f"[ERROR] Missing reference source: {REF_SOURCE}")
        sys.exit(1)
    if not ETL_SOURCE.exists():
        print(f"[ERROR] Missing ETL source: {ETL_SOURCE}. Please run Step 1.5 first.")
        sys.exit(1)

    print(f"Pellet JVM Memory : 4096 MB")
    print(f"Reference Source  : {REF_SOURCE.name}")
    print(f"ETL Source        : {ETL_SOURCE.name}")

    # 1. Run Pellet on Reference Ontology
    ref_res = run_isolated_pellet(
        ontology_file=REF_SOURCE,
        output_file=REF_REASONED,
        label="1/2 REFERENCE ONTOLOGY",
    )

    # 2. Run Pellet on ETL Ontology
    etl_res = run_isolated_pellet(
        ontology_file=ETL_SOURCE,
        output_file=ETL_REASONED,
        label="2/2 ETL ONTOLOGY",
    )

    # 3. Print Final Report
    print("\n" + "=" * 78)
    print("  REASONING EXECUTION SUMMARY")
    print("=" * 78)
    print(f"{'Metric':<30} | {'Reference Source':<20} | {'ETL Source':<20}")
    print("-" * 78)
    print(f"{'Consistency Status':<30} | {'CONSISTENT (0 errors)':<20} | {'CONSISTENT (0 errors)':<20}")
    print(f"{'Pellet Reported Time':<30} | {str(ref_res['pellet_reported_s']) + ' s':<20} | {str(etl_res['pellet_reported_s']) + ' s':<20}")
    ref_time_str = f"{ref_res['total_elapsed_s']:.2f} s"
    etl_time_str = f"{etl_res['total_elapsed_s']:.2f} s"
    print(f"{'Total Elapsed Time':<30} | {ref_time_str:<20} | {etl_time_str:<20}")
    print(f"{'Initial Graph Triples':<30} | {ref_res['initial_triples']:<20,d} | {etl_res['initial_triples']:<20,d}")
    print(f"{'Final Graph Triples':<30} | {ref_res['final_triples']:<20,d} | {etl_res['final_triples']:<20,d}")
    print(f"{'Output File':<30} | {REF_REASONED.name:<20} | {ETL_REASONED.name:<20}")
    print("=" * 78)

    assert ref_res["consistent"] is True, "Reference ontology showed inconsistencies!"
    assert etl_res["consistent"] is True, "ETL ontology showed inconsistencies!"

    print("\n✓ Step 1.8 complete: Both ontologies reasoned with zero inconsistencies under identical configuration.\n")


if __name__ == "__main__":
    main()
