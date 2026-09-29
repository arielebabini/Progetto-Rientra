"""
semantic_etl.core.r2rml_runner
──────────────────────────────
Generic W3C R2RML materialization runner using Morph-KGC.
Completely domain-agnostic with no specific schema or application references.
"""

from __future__ import annotations

import logging
from typing import Any

logger = logging.getLogger(__name__)

_SAFE_ANY: Any = None
_DEPS_OK = True

try:
    import morph_kgc
    from rdflib import Graph
except ImportError:
    _DEPS_OK = False
    morph_kgc = _SAFE_ANY
    Graph = _SAFE_ANY
    logger.warning("morph_kgc or rdflib not installed — R2RML runner unavailable.")


def is_engine_available() -> bool:
    """Check if Morph-KGC and RDFLib dependencies are loaded."""
    return _DEPS_OK


def run_r2rml(mapping_path: str, db_file: str, source_name: str = "DataSource") -> Any:
    """
    Run Morph-KGC engine against an SQLite database and R2RML mapping file.
    Returns an rdflib.Graph containing the materialized triples.
    """
    if not _DEPS_OK:
        raise RuntimeError(
            "morph-kgc and rdflib are required to run R2RML materialization. "
            "Install with: pip install morph-kgc rdflib"
        )

    config = f"""
[CONFIGURATION]
output_format=N-TRIPLES

[{source_name}]
mappings={mapping_path}
db_url=sqlite:///{db_file}
"""
    logger.debug("[r2rml_runner] Materializing triples via Morph-KGC for %s", mapping_path)
    return morph_kgc.materialize(config)
