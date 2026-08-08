"""OpenAPI export helper — writes the OpenAPI schema to a file deterministically.

Also injects publicly documented schemas that are not directly referenced
by any endpoint response_model (e.g. SSE event payloads, async result types).
"""

import json
import sys
from pathlib import Path

from pydantic import BaseModel


def _collect_extra_schemas() -> list[type[BaseModel]]:
    """Return public schemas that must be in OpenAPI but aren't auto-included.

    These schemas are part of the documented API contract but are not directly
    referenced by any endpoint's ``response_model``. Examples include:
    - SSE event payloads (referenced only via manual $ref in response dicts)
    - Async result types (referenced only as a later-polled response)
    """
    from src.schemas.common import AgentProgressEvent
    from src.schemas.knowledge import IngestionResult

    return [AgentProgressEvent, IngestionResult]


def _inject_missing_schemas(schema: dict, models: list[type[BaseModel]]) -> None:
    """Add Pydantic model JSON schemas into an OpenAPI components/schemas dict.

    Only inserts schemas that are not already present.
    """
    existing = schema.setdefault("components", {}).setdefault("schemas", {})

    for model in models:
        name = model.__name__
        if name not in existing:
            model_schema = model.model_json_schema()
            # Remove Pydantic-internal keys that don't belong in OpenAPI
            existing[name] = model_schema


def _normalize_openapi_refs(schema: dict) -> None:
    """Rewrite Pydantic v2 $defs refs as OpenAPI #/components/schemas/ refs.

    When Pydantic generates a JSON schema for a model that contains nested
    models, it uses ``$defs`` internally. OpenAPI expects all schemas to live
    under ``#/components/schemas/``. This function inlines any ``$defs``
    entries into the components block and rewrites the ``$ref`` paths.
    """
    schemas = schema.setdefault("components", {}).setdefault("schemas", {})

    for schema_name, model_schema in list(schemas.items()):
        defs = model_schema.get("$defs", {})
        if not defs:
            continue

        # Move each $def entry to the top-level components/schemas
        for def_name, def_schema in defs.items():
            if def_name not in schemas:
                schemas[def_name] = def_schema

        # Rewrite $ref paths from #/$defs/X to #/components/schemas/X
        _rewrite_refs(model_schema, {f"#/$defs/{k}": f"#/components/schemas/{k}" for k in defs})

        # Remove $defs from this schema
        del model_schema["$defs"]


def _rewrite_refs(obj, mapping: dict[str, str]) -> None:
    """Recursively rewrite $ref values in a JSON-serialisable object."""
    if isinstance(obj, dict):
        if "$ref" in obj and obj["$ref"] in mapping:
            obj["$ref"] = mapping[obj["$ref"]]
        for value in obj.values():
            _rewrite_refs(value, mapping)
    elif isinstance(obj, list):
        for item in obj:
            _rewrite_refs(item, mapping)


def export_openapi(output_path: str | None = None) -> str:
    """Export the FastAPI OpenAPI schema as stable JSON.

    Args:
        output_path: Where to write the JSON file. If None, writes to
                     packages/contracts/openapi.json relative to the repo root.

    Returns:
        The path where the schema was written.
    """
    from .main import app

    schema = app.openapi()

    # Inject schemas that are publicly documented but not auto-referenced
    extra = _collect_extra_schemas()
    _inject_missing_schemas(schema, extra)

    # Normalise any Pydantic v2 $defs refs into OpenAPI #/components/schemas/
    _normalize_openapi_refs(schema)

    if output_path is None:
        repo_root = Path(__file__).resolve().parent.parent.parent.parent
        output_path = str(repo_root / "packages" / "contracts" / "openapi.json")

    with open(output_path, "w") as f:
        json.dump(schema, f, indent=2, sort_keys=True, ensure_ascii=False)
        f.write("\n")

    return output_path


def check_operation_ids(schema: dict) -> list[str]:
    """Check that all operation IDs are unique. Returns list of duplicates."""
    paths = schema.get("paths", {})
    ids: list[str] = []
    for path_item in paths.values():
        for method in ("get", "post", "put", "delete", "patch", "options", "head", "trace"):
            operation = path_item.get(method, {})
            op_id = operation.get("operationId")
            if op_id:
                ids.append(op_id)

    seen = set()
    dupes = []
    for op_id in ids:
        if op_id in seen:
            dupes.append(op_id)
        seen.add(op_id)

    return dupes


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else None
    result = export_openapi(path)
    print(f"OpenAPI schema written to: {result}")

    # Check for duplicate operation IDs
    from .main import app

    schema = app.openapi()
    # Inject extras into this check-schema too so we can verify them
    extra = _collect_extra_schemas()
    _inject_missing_schemas(schema, extra)
    _normalize_openapi_refs(schema)

    dupes = check_operation_ids(schema)
    if dupes:
        print(f"ERROR: Duplicate operation IDs found: {dupes}", file=sys.stderr)
        sys.exit(1)
