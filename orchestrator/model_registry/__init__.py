"""NorthStar model experiment registry and read-only comparator (#466)."""

from __future__ import annotations

from orchestrator.model_registry.catalog import (
    credential_presence,
    default_catalog,
    filter_models,
    load_catalog,
)
from orchestrator.model_registry.compare import (
    COMPARE_SCHEMA_VERSION,
    compare_models,
)
from orchestrator.model_registry.schema import (
    ALLOWED_PROVIDERS,
    ALLOWED_ROLES,
    ALLOWED_TASK_CLASSES,
    SCHEMA_VERSION,
    ModelCatalog,
    ModelEntry,
    ModelRegistryError,
    catalog_from_dict,
    catalog_to_dict,
    entry_from_dict,
    entry_to_dict,
    locked_registry_fields,
    validate_catalog,
    validate_entry,
)

__all__ = [
    "ALLOWED_PROVIDERS",
    "ALLOWED_ROLES",
    "ALLOWED_TASK_CLASSES",
    "COMPARE_SCHEMA_VERSION",
    "ModelCatalog",
    "ModelEntry",
    "ModelRegistryError",
    "SCHEMA_VERSION",
    "catalog_from_dict",
    "catalog_to_dict",
    "compare_models",
    "credential_presence",
    "default_catalog",
    "entry_from_dict",
    "entry_to_dict",
    "filter_models",
    "load_catalog",
    "locked_registry_fields",
    "validate_catalog",
    "validate_entry",
]
