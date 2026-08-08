from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import get_settings
from .jobs.memory import InMemoryJobStore
from .jobs.runner import JobRunner
from .routes import (
    evaluations_router,
    health_router,
    jobs_router,
    knowledge_router,
    plans_router,
    replans_router,
)
from .workflows.factory import create_workflows

settings = get_settings()


def create_app() -> FastAPI:
    app = FastAPI(
        title="DoneAI API",
        version="0.1.0",
        description=(
            "Anonymous goal-to-plan execution API.\n\n"
            "Turn goals into structured plans, submit work for AI evaluation, "
            "and adapt plans as you progress — all without an account.\n\n"
            "## Contract ownership\n"
            "This OpenAPI schema is the **canonical source** for all API contracts. "
            "TypeScript types are generated from this schema — never edited manually.\n\n"
            "## Authentication\n"
            "No user authentication is required. Admin endpoints require "
            "an `X-Admin-Token` header.\n\n"
            "## Privacy\n"
            "User goals, plans, submissions, and evaluations are never persisted "
            "on the server. See the `/privacy` page and `docs/PRIVACY.md`."
        ),
        docs_url="/docs" if settings.api_env == "development" else None,
        openapi_tags=[
            {"name": "health", "description": "Service health"},
            {
                "name": "plans",
                "description": "Goal-to-plan generation. Submit a goal, receive a structured plan.",
            },
            {
                "name": "jobs",
                "description": "Async job status and streaming progress events.",
            },
            {
                "name": "evaluations",
                "description": "Rubric-based task submission evaluation.",
            },
            {
                "name": "replans",
                "description": "Adaptive replanning — regenerate future tasks, preserve completed work.",
            },
            {
                "name": "admin",
                "description": "Admin-protected endpoints for knowledge management.",
            },
        ],
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type", "X-Admin-Token"],
    )

    # ── Application services ──────────────────────────────────
    job_store = InMemoryJobStore()
    workflows = create_workflows()
    job_runner = JobRunner(store=job_store, workflow=workflows.planning)

    # Store on app state for route access
    app.state.job_store = job_store
    app.state.job_runner = job_runner
    app.state.workflows = workflows

    app.include_router(health_router)
    app.include_router(plans_router)
    app.include_router(jobs_router)
    app.include_router(evaluations_router)
    app.include_router(replans_router)
    app.include_router(knowledge_router)

    _patch_openapi(app)

    return app


def _patch_openapi(app: FastAPI) -> None:
    """Inject publicly documented schemas into the live OpenAPI output.

    Some schemas are part of the public API contract but are not directly
    referenced by any endpoint's ``response_model``. This ensures they
    appear both in the live ``/openapi.json`` endpoint and in exported files.
    """
    from .schemas.common import AgentProgressEvent
    from .schemas.knowledge import IngestionResult

    _extra_schemas: list[type] = [AgentProgressEvent, IngestionResult]

    _original_openapi = app.openapi

    def _patched_openapi():
        schema = _original_openapi()
        existing = schema.setdefault("components", {}).setdefault("schemas", {})
        for model in _extra_schemas:
            name = model.__name__
            if name not in existing:
                model_schema = model.model_json_schema()
                # Inline any $defs entries and rewrite refs
                defs = model_schema.pop("$defs", {})
                for def_name, def_schema in defs.items():
                    if def_name not in existing:
                        existing[def_name] = def_schema
                _rewrite_openapi_refs(
                    model_schema,
                    {f"#/$defs/{k}": f"#/components/schemas/{k}" for k in defs},
                )
                existing[name] = model_schema
        return schema

    app.openapi = _patched_openapi


def _rewrite_openapi_refs(obj: object, mapping: dict[str, str]) -> None:
    """Recursively rewrite $ref values in a JSON-serialisable object."""
    if isinstance(obj, dict):
        if "$ref" in obj and obj["$ref"] in mapping:
            obj["$ref"] = mapping[obj["$ref"]]
        for value in obj.values():
            _rewrite_openapi_refs(value, mapping)
    elif isinstance(obj, list):
        for item in obj:
            _rewrite_openapi_refs(item, mapping)


app = create_app()
