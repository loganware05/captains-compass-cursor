"""Deterministic JSON Schema validation without external dependencies."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

SCHEMA_DIR = Path(__file__).resolve().parent

SCHEMA_FILES = (
    "capability.schema.json",
    "task.schema.json",
    "agent-manifest.schema.json",
    "model-profile.schema.json",
    "candidate-capability.schema.json",
    "execution-run.schema.json",
    "experience.schema.json",
    "evaluation.schema.json",
    "routing-proposal.schema.json",
    "agent-proficiency.schema.json",
    "persistent-role-promotion.schema.json",
    "knowledge-item.schema.json",
    "procedure-promotion.schema.json",
    "vector-index.schema.json",
    "embedding-index.schema.json",
    "code-review-report.schema.json",
    "pr-quality-report.schema.json",
    "pr-quality-manifest.schema.json",
    "intent-pack.schema.json",
    "github-allowlist.schema.json",
    "agentic-security-allowlist.schema.json",
    "finding-outcome.schema.json",
    "repair-run.schema.json",
    "context-inode.schema.json",
    "context-route.schema.json",
    "skill-inode.schema.json",
    "behavior-evaluation.schema.json",
    "behavior-pattern.schema.json",
    "behavior-candidate.schema.json",
    "instruction.schema.json",
    "prompt-bundle.schema.json",
    "prompt-eval-report.schema.json",
    "behavior-policy.schema.json",
    "policy-promotion-event.schema.json",
    "shadow-report.schema.json",
    "project-status-snapshot.schema.json",
    "status-reconcile-proposal.schema.json",
    "scope-ledger.schema.json",
    "execution-provenance.schema.json",
    "behavior-exemplar.schema.json",
    "project-state-snapshot.schema.json",
    "brain-context-response.schema.json",
    "session-observation.schema.json",
    "session-memory-search-response.schema.json",
    "project-difficulty-assessment.schema.json",
    "cycle-state.schema.json",
    "learning-review.schema.json",
    "model-route-proposal.schema.json",
    "model-route-eval-report.schema.json",
    "rea-evidence-packet.schema.json",
    "training-export-manifest.schema.json",
    "training-export-review.schema.json",
    "e2e-cognitive-core-report.schema.json",
    "oversight-run.schema.json",
    "specialized-model-baseline-report.schema.json",
    "specialized-model-dataset.schema.json",
    "specialized-model-lora-run.schema.json",
    "specialized-model-gpu-job.schema.json",
    "specialized-model-gpu-run.schema.json",
    "adaptive-intelligence-scorecard.schema.json",
    "n4-benchmark-report.schema.json",
    "n5-feedback-report.schema.json",
    "wave-ledger.schema.json",
    "t3-usage-snapshot.schema.json",
    "sprint-candidates.schema.json",
)


class ValidationError(ValueError):
    """Raised when an instance fails schema validation."""


def schemas_dir() -> Path:
    return SCHEMA_DIR


def load_schema(name: str) -> dict[str, Any]:
    path = SCHEMA_DIR / name
    if not path.is_file():
        raise FileNotFoundError(f"schema not found: {path}")
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)


def validate(instance: Any, schema: dict[str, Any], *, path: str = "$") -> None:
    """Validate instance against a JSON Schema subset (types, required, enum, const, anyOf)."""
    if "anyOf" in schema:
        errors = []
        for branch in schema["anyOf"]:
            try:
                validate(instance, branch, path=path)
                break
            except ValidationError as exc:
                errors.append(str(exc))
        else:
            raise ValidationError(
                f"{path}: no anyOf branch matched ({'; '.join(errors[:3])})"
            )

    schema_type = schema.get("type")
    if schema_type is not None:
        _check_type(instance, schema_type, path)

    if "const" in schema and instance != schema["const"]:
        raise ValidationError(f"{path}: expected const {schema['const']!r}, got {instance!r}")

    if "enum" in schema and instance not in schema["enum"]:
        raise ValidationError(
            f"{path}: value {instance!r} not in enum {schema['enum']!r}"
        )

    if schema_type == "object":
        if not isinstance(instance, dict):
            raise ValidationError(f"{path}: expected object, got {type(instance).__name__}")
        if schema.get("additionalProperties") is False:
            allowed = set(schema.get("properties", {}))
            extra = set(instance) - allowed
            if extra:
                raise ValidationError(f"{path}: unexpected properties {sorted(extra)}")
        for key in schema.get("required", []):
            if key not in instance:
                raise ValidationError(f"{path}: missing required property {key!r}")
        for key, prop_schema in schema.get("properties", {}).items():
            if key in instance:
                validate(instance[key], prop_schema, path=f"{path}.{key}")

    elif schema_type == "array":
        if not isinstance(instance, list):
            raise ValidationError(f"{path}: expected array, got {type(instance).__name__}")
        min_items = schema.get("minItems")
        if min_items is not None and len(instance) < min_items:
            raise ValidationError(f"{path}: expected at least {min_items} items")
        item_schema = schema.get("items")
        if item_schema:
            for index, item in enumerate(instance):
                validate(item, item_schema, path=f"{path}[{index}]")

    elif schema_type == "string":
        if not isinstance(instance, str):
            raise ValidationError(f"{path}: expected string, got {type(instance).__name__}")
        min_length = schema.get("minLength")
        if min_length is not None and len(instance) < min_length:
            raise ValidationError(f"{path}: string shorter than minLength {min_length}")

    elif schema_type == "integer":
        if not isinstance(instance, int) or isinstance(instance, bool):
            raise ValidationError(f"{path}: expected integer, got {type(instance).__name__}")
        minimum = schema.get("minimum")
        if minimum is not None and instance < minimum:
            raise ValidationError(f"{path}: integer below minimum {minimum}")

    elif schema_type == "number":
        if not isinstance(instance, (int, float)) or isinstance(instance, bool):
            raise ValidationError(f"{path}: expected number, got {type(instance).__name__}")
        minimum = schema.get("minimum")
        maximum = schema.get("maximum")
        if minimum is not None and instance < minimum:
            raise ValidationError(f"{path}: number below minimum {minimum}")
        if maximum is not None and instance > maximum:
            raise ValidationError(f"{path}: number above maximum {maximum}")

    elif schema_type == "boolean":
        if not isinstance(instance, bool):
            raise ValidationError(f"{path}: expected boolean, got {type(instance).__name__}")


def _check_type(instance: Any, schema_type: str, path: str) -> None:
    if schema_type == "object" and not isinstance(instance, dict):
        raise ValidationError(f"{path}: expected object, got {type(instance).__name__}")
    if schema_type == "array" and not isinstance(instance, list):
        raise ValidationError(f"{path}: expected array, got {type(instance).__name__}")
    if schema_type == "string" and not isinstance(instance, str):
        raise ValidationError(f"{path}: expected string, got {type(instance).__name__}")
    if schema_type == "integer" and (not isinstance(instance, int) or isinstance(instance, bool)):
        raise ValidationError(f"{path}: expected integer, got {type(instance).__name__}")
    if schema_type == "number" and (
        not isinstance(instance, (int, float)) or isinstance(instance, bool)
    ):
        raise ValidationError(f"{path}: expected number, got {type(instance).__name__}")
    if schema_type == "boolean" and not isinstance(instance, bool):
        raise ValidationError(f"{path}: expected boolean, got {type(instance).__name__}")


def validate_document(instance: Any, schema_name: str) -> None:
    schema = load_schema(schema_name)
    validate(instance, schema)


def all_schema_files_present(root: Path | None = None) -> list[str]:
    """Return missing schema filenames relative to orchestrator/schemas/."""
    base = root or SCHEMA_DIR
    missing = []
    for name in SCHEMA_FILES:
        if not (base / name).is_file():
            missing.append(name)
    return missing
