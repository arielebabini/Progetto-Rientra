"""
semantic_etl.core.pipeline
──────────────────────────
Core orchestrator for semantic RDB2RDF ETL pipelines.
Manages execution lifecycle, Morph-KGC materialization, structured logging,
fine-grained stage timing, transactional backups, and XML injection.
Completely domain-agnostic with zero references to specific schemas or applications.
"""

from __future__ import annotations

import logging
import shutil
import time
from pathlib import Path
from typing import Any, Optional

from semantic_etl.core.base_profile import BaseProfile
from semantic_etl.core.models import ImportResult, ValidationErrorItem
from semantic_etl.core.r2rml_runner import is_engine_available, run_r2rml
from semantic_etl.core.sqlite_engine import export_db_to_file, load_sql

logger = logging.getLogger(__name__)


class SemanticETLPipeline:
    """
    Domain-agnostic orchestrator for executing RDB2RDF semantic pipelines.
    Configured with a pluggable BaseProfile implementation.
    """

    def __init__(self, profile: BaseProfile):
        self.profile = profile

    def run(
        self,
        sql_path: str,
        ontology_path: str,
        mapping_path: str,
    ) -> ImportResult:
        """
        Execute full semantic import pipeline:
          1. In-memory SQLite loading & SQL parsing
          2. Ontology context extraction
          3. Pre-validation against profile rules (zero-mutation abort on error)
          4. Entity classification (new vs updated vs identical/skipped)
          5. View creation & data preparation
          6. W3C R2RML materialization via Morph-KGC
          7. RDF/XML individual block generation
          8. Safe atomic injection with backup
        """
        t_start = time.perf_counter()
        timings: dict[str, float] = {}

        if not is_engine_available():
            logger.error("[core.pipeline] Semantic engine dependencies not available.")
            return ImportResult(
                error="Required dependencies (morph-kgc, rdflib) are not installed."
            )

        result = ImportResult()

        try:
            # ── 1. Load SQL Dataset ──────────────────────────────────────────
            t0 = time.perf_counter()
            logger.info("[core.pipeline] Loading SQL dataset: %s", sql_path)
            try:
                conn = load_sql(sql_path)
            except Exception as sql_err:
                logger.error("[core.pipeline] SQL load failure: %s", sql_err)
                result.validation_errors = [
                    ValidationErrorItem(
                        category="schema",
                        message=f"Syntax or execution error in SQL file: {sql_err}",
                        fix_hint="Verify the SQL file syntax and statement structure.",
                    ).to_dict()
                ]
                result.error = f"SQL execution error: {sql_err}"
                return result
            timings["t_load_sql"] = time.perf_counter() - t0

            # ── 2. Load Ontology Context ─────────────────────────────────────
            t0 = time.perf_counter()
            logger.info("[core.pipeline] Reading target ontology: %s", ontology_path)
            rdf_text = Path(ontology_path).read_text(encoding="utf-8")
            onto_context = self.profile.load_ontology_context(ontology_path, rdf_text)
            timings["t_load_ontology"] = time.perf_counter() - t0

            # ── 3. Pre-Validation ────────────────────────────────────────────
            t0 = time.perf_counter()
            logger.info("[core.pipeline] Running profile validation (%s)...", self.profile.name)
            validation_errors = self.profile.validate(conn, onto_context, rdf_text)
            timings["t_validate"] = time.perf_counter() - t0

            if validation_errors:
                err_count = len(validation_errors)
                logger.warning(
                    "[core.pipeline] Validation failed with %d issue(s). Import aborted safely.",
                    err_count,
                )
                result.validation_errors = [e.to_dict() for e in validation_errors]
                result.error = (
                    f"Validation failed: found {err_count} issue(s) in the dataset. "
                    "Import was blocked to preserve ontology consistency."
                )
                conn.close()
                timings["t_total"] = time.perf_counter() - t_start
                result.timings = timings
                return result

            # ── 4. Ensure Mapping ────────────────────────────────────────────
            t0 = time.perf_counter()
            logger.info("[core.pipeline] Ensuring mapping file: %s", mapping_path)
            self.profile.ensure_mapping(ontology_path, mapping_path)
            timings["t_ensure_mapping"] = time.perf_counter() - t0

            # ── 5. Entity Classification (Diffing) ───────────────────────────
            t0 = time.perf_counter()
            logger.info("[core.pipeline] Classifying incoming entities...")
            from rdflib import Graph
            g_existing = Graph()
            g_existing.parse(ontology_path, format="xml")

            new_ids, updated_ids, skipped_ids = self.profile.classify_entities(
                conn, onto_context, rdf_text, g_existing
            )
            timings["t_classify"] = time.perf_counter() - t0

            result.new_entity_ids   = new_ids
            result.updated_ids      = updated_ids
            result.skipped_ids      = skipped_ids
            result.entities_added   = len(new_ids)
            result.entities_updated = len(updated_ids)
            result.entities_skipped = len(skipped_ids)

            logger.info(
                "[core.pipeline] Classification: %d new, %d updated, %d skipped",
                len(new_ids),
                len(updated_ids),
                len(skipped_ids),
            )

            entities_to_process = set(new_ids + updated_ids)
            if not entities_to_process:
                logger.info("[core.pipeline] No entities require processing. Import complete.")
                conn.close()
                timings["t_total"] = time.perf_counter() - t_start
                result.timings = timings
                return result

            # ── 6. Remove Previous Blocks for Updated Entities ───────────────
            if updated_ids:
                logger.info(
                    "[core.pipeline] Purging existing RDF blocks for %d updated entities",
                    len(updated_ids),
                )
                rdf_text = self.profile.remove_entities_from_rdf(rdf_text, updated_ids)

            # ── 7. Create Auxiliary Views ────────────────────────────────────
            t0 = time.perf_counter()
            logger.info("[core.pipeline] Building auxiliary views for R2RML...")
            rec_ok, rec_skip, rel_ok, rel_skip = self.profile.create_views(conn, onto_context)
            result.records_valid      = rec_ok
            result.records_skipped    = rec_skip
            result.relations_valid    = rel_ok
            result.relations_skipped  = rel_skip
            timings["t_create_views"] = time.perf_counter() - t0

            # ── 8. Materialize via Morph-KGC ─────────────────────────────────
            t0 = time.perf_counter()
            db_file = export_db_to_file(conn)
            try:
                logger.info("[core.pipeline] Running Morph-KGC materialization...")
                materialized_graph = run_r2rml(mapping_path, db_file)
            finally:
                Path(db_file).unlink(missing_ok=True)
            timings["t_materialize"] = time.perf_counter() - t0

            # ── 9. Generate RDF/XML Blocks ───────────────────────────────────
            t0 = time.perf_counter()
            logger.info("[core.pipeline] Translating materialized graph into RDF/XML blocks...")
            blocks = self.profile.triples_to_rdfxml_blocks(
                materialized_graph, entities_to_process
            )
            timings["t_serialize_xml"] = time.perf_counter() - t0

            # ── 10. Atomic File Injection with Backup ────────────────────────
            t0 = time.perf_counter()
            closing_tag = self.profile.closing_tag
            if closing_tag not in rdf_text:
                conn.close()
                result.error = f"Closing tag '{closing_tag}' not found in ontology file."
                return result

            backup_path = ontology_path + ".bak"
            shutil.copy2(ontology_path, backup_path)
            result.backup_path = backup_path

            injection_header = f"\n\n\n    <!-- ===== IMPORTED / UPDATED ENTITIES ({self.profile.name.upper()}) ===== -->\n\n"
            injection = injection_header + "\n\n".join(blocks) + "\n\n"
            updated_text = rdf_text.replace(closing_tag, injection + closing_tag, 1)
            Path(ontology_path).write_text(updated_text, encoding="utf-8")
            timings["t_inject_and_save"] = time.perf_counter() - t0
            logger.info("[core.pipeline] Injected %d XML block(s) into ontology.", len(blocks))

            # ── 11. Extract Summary Details ──────────────────────────────────
            details = self.profile.extract_details(
                conn, onto_context, sorted(list(entities_to_process)), updated_ids
            )
            result.details = details
            conn.close()

            timings["t_total"] = time.perf_counter() - t_start
            result.timings = timings
            logger.info(
                "[core.pipeline] Pipeline execution finished successfully in %.3fs.",
                timings["t_total"],
            )

        except Exception as exc:
            logger.exception("[core.pipeline] Pipeline execution error: %s", exc)
            result.error = str(exc)
            timings["t_total"] = time.perf_counter() - t_start
            result.timings = timings

        return result
