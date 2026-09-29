"""
semantic_etl.core.models
────────────────────────
Generic data transfer models for the semantic ETL pipeline.
Contains zero domain-specific references or hardcoded schema strings.
"""

from __future__ import annotations

import dataclasses
from dataclasses import dataclass
from typing import Any, Optional


@dataclass
class ValidationErrorItem:
    """Represents a specific validation issue found in an imported SQL dataset."""
    category: str        # e.g., 'schema', 'entity', 'integrity', 'ontology_conflict'
    message: str         # Clear explanation of the issue
    entity_id: Optional[str] = None
    field: Optional[str] = None
    value: Optional[str] = None
    fix_hint: Optional[str] = None
    extra: dict[str, Any] = dataclasses.field(default_factory=dict)

    def __getattr__(self, name: str) -> Any:
        if name in self.extra:
            return self.extra[name]
        raise AttributeError(f"'{type(self).__name__}' has no attribute '{name}'")

    def __setattr__(self, name: str, val: Any) -> None:
        if name in ("category", "message", "entity_id", "field", "value", "fix_hint", "extra"):
            super().__setattr__(name, val)
        else:
            self.extra[name] = val

    def to_dict(self) -> dict[str, Any]:
        res = {
            "category": self.category,
            "message": self.message,
            "entity_id": self.entity_id,
            "field": self.field,
            "value": self.value,
            "fix_hint": self.fix_hint,
        }
        res.update(self.extra)
        return res


@dataclass
class ImportResult:
    """Generic summary returned after a dataset import attempt."""
    entities_added:       int = 0
    entities_updated:     int = 0
    entities_skipped:     int = 0
    records_valid:        int = 0
    records_skipped:      int = 0
    relations_valid:      int = 0
    relations_skipped:    int = 0
    backup_path:          str = ""
    new_entity_ids:       list[str] = dataclasses.field(default_factory=list)
    updated_ids:          list[str] = dataclasses.field(default_factory=list)
    skipped_ids:          list[str] = dataclasses.field(default_factory=list)
    details:              list[dict] = dataclasses.field(default_factory=list)
    validation_errors:    list[dict] = dataclasses.field(default_factory=list)
    error:                Optional[str] = None
    timings:              dict[str, float] = dataclasses.field(default_factory=dict)
    metadata:             dict[str, Any] = dataclasses.field(default_factory=dict)

    def __getattr__(self, name: str) -> Any:
        if name in self.metadata:
            return self.metadata[name]
        raise AttributeError(f"'{type(self).__name__}' has no attribute '{name}'")

    def __setattr__(self, name: str, val: Any) -> None:
        if name in (
            "entities_added",
            "entities_updated",
            "entities_skipped",
            "records_valid",
            "records_skipped",
            "relations_valid",
            "relations_skipped",
            "backup_path",
            "new_entity_ids",
            "updated_ids",
            "skipped_ids",
            "details",
            "validation_errors",
            "error",
            "timings",
            "metadata",
        ):
            super().__setattr__(name, val)
        else:
            self.metadata[name] = val
