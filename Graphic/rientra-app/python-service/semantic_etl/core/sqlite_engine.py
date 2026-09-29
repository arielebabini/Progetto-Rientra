"""
semantic_etl.core.sqlite_engine
───────────────────────────────
Generic SQLite in-memory execution and temporary database dump utilities.
Completely domain-agnostic with no specific schema or application references.
"""

from __future__ import annotations

import re
import sqlite3
import tempfile
from pathlib import Path


def sanitize_id(raw_id: str) -> str:
    """Sanitize arbitrary string into safe alphanumeric URI/SQL identifier."""
    return re.sub(r"[^A-Za-z0-9_\-]", "_", str(raw_id).strip())


def load_sql(sql_path: str) -> sqlite3.Connection:
    """
    Execute an arbitrary SQL script in an in-memory SQLite connection.
    Enables Row factory for dictionary-style row access.
    """
    sql_text = Path(sql_path).read_text(encoding="utf-8")
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.executescript(sql_text)
    return conn


def export_db_to_file(conn: sqlite3.Connection) -> str:
    """
    Dump in-memory SQLite database into a temporary on-disk file
    to allow external CLI/library engines (e.g. Morph-KGC) to query it.
    """
    tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    tmp.close()
    disk = sqlite3.connect(tmp.name)
    for line in conn.iterdump():
        try:
            disk.execute(line)
        except sqlite3.Error:
            pass
    disk.commit()
    disk.close()
    return tmp.name
