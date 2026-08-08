"""Tests for OpenAPI schema quality and contract completeness."""

import pytest
from httpx import AsyncClient

from src.config import get_settings


def _get_schema(client_context):
    """Helper to fetch and return OpenAPI schema once per test class."""
    # Pytest will inject `client` via the fixture — we use a sentinel pattern
    raise NotImplementedError("Use the client fixture directly")


@pytest.mark.asyncio
class TestOpenApiSchema:
    async def test_openapi_json_accessible(self, client: AsyncClient) -> None:
        response = await client.get("/openapi.json")
        assert response.status_code == 200
        schema = response.json()
        assert "openapi" in schema

    async def test_openapi_has_title(self, client: AsyncClient) -> None:
        response = await client.get("/openapi.json")
        schema = response.json()
        assert schema["info"]["title"] == "DoneAI API"
        assert schema["info"]["version"] == "0.1.0"

    async def test_operation_ids_unique(self, client: AsyncClient) -> None:
        response = await client.get("/openapi.json")
        schema = response.json()

        paths = schema.get("paths", {})
        ids: list[str] = []
        for path_item in paths.values():
            for method in ("get", "post", "put", "delete", "patch", "options", "head"):
                operation = path_item.get(method, {})
                op_id = operation.get("operationId")
                if op_id:
                    ids.append(op_id)

        assert len(ids) == len(set(ids)), f"Duplicate operation IDs: {ids}"

    async def test_all_non_health_post_endpoints_have_501(self, client: AsyncClient) -> None:
        """Every POST endpoint (except health) documents a 501 response."""
        response = await client.get("/openapi.json")
        schema = response.json()

        paths = schema.get("paths", {})
        for path, path_item in paths.items():
            if path == "/health":
                continue
            for method, operation in path_item.items():
                if method.upper() == "POST":
                    responses = operation.get("responses", {})
                    assert "501" in responses, (
                        f"{method.upper()} {path} missing 501 response"
                    )

    async def test_shared_error_response_schema_present(self, client: AsyncClient) -> None:
        response = await client.get("/openapi.json")
        schema = response.json()
        schemas = schema.get("components", {}).get("schemas", {})
        assert "ApiErrorResponse" in schemas
        assert "ApiErrorCode" in schemas

    async def test_no_secrets_in_openapi(self, client: AsyncClient) -> None:
        response = await client.get("/openapi.json")
        raw = response.text

        settings = get_settings()
        # Admin token must never appear
        assert settings.admin_token not in raw
        # Non-empty API keys must never appear
        if settings.ai_api_key:
            assert settings.ai_api_key not in raw
        # Never leak API key patterns
        assert "sk-" not in raw

    async def test_no_internal_config_in_openapi(self, client: AsyncClient) -> None:
        response = await client.get("/openapi.json")
        schema = response.json()
        schemas = schema.get("components", {}).get("schemas", {})
        assert "Settings" not in schemas
        assert "Config" not in schemas

    async def test_required_schemas_present(self, client: AsyncClient) -> None:
        response = await client.get("/openapi.json")
        schema = response.json()
        schemas = schema.get("components", {}).get("schemas", {})

        required = [
            # Common
            "HealthResponse",
            "ApiErrorResponse",
            "ApiErrorDetail",
            "ApiErrorCode",
            "AgentProgressEvent",
            # Plan
            "GoalIntakeRequest",
            "CreatePlanRequest",
            "CreatePlanAcceptedResponse",
            "PlanResultResponse",
            "ProjectPlan",
            "TaskNode",
            "Stage",
            # Evaluation
            "EvaluationRequest",
            "EvaluationResponse",
            "EvaluationResult",
            # Replan
            "ReplanRequest",
            "ReplanResponse",
            "ReplanProposal",
            # Knowledge
            "IngestionRequest",
            "IngestionAcceptedResponse",
            "IngestionResult",
            "KnowledgeSourceManifest",
        ]
        missing = [name for name in required if name not in schemas]
        assert not missing, f"Missing schemas: {missing}"

    async def test_sse_media_type_documented(self, client: AsyncClient) -> None:
        response = await client.get("/openapi.json")
        schema = response.json()

        paths = schema.get("paths", {})
        events_path = paths.get("/api/v1/jobs/{job_id}/events", {})
        get_op = events_path.get("get", {})

        responses = get_op.get("responses", {})
        sse_200 = responses.get("200", {})
        content = sse_200.get("content", {})
        assert "text/event-stream" in content, (
            "SSE endpoint must document text/event-stream media type"
        )

    # ── New contract-completeness tests ────────────────────────

    async def test_health_declares_200(self, client: AsyncClient) -> None:
        response = await client.get("/openapi.json")
        schema = response.json()
        health = schema["paths"]["/health"]["get"]
        assert "200" in health["responses"]

    async def test_create_plan_declares_202_success(self, client: AsyncClient) -> None:
        response = await client.get("/openapi.json")
        schema = response.json()
        plan = schema["paths"]["/api/v1/plans"]["post"]
        assert "202" in plan["responses"]
        # FastAPI uses the response_model as the default (2XX) response
        plan_202 = plan["responses"]["202"]
        assert "content" in plan_202 or "$ref" in str(plan["responses"])
        # The CreatePlanAcceptedResponse schema should be referenced
        assert "CreatePlanAcceptedResponse" in str(plan["responses"])

    async def test_job_result_declares_200_success(self, client: AsyncClient) -> None:
        response = await client.get("/openapi.json")
        schema = response.json()
        result = schema["paths"]["/api/v1/jobs/{job_id}/result"]["get"]
        assert "200" in result["responses"]
        assert "PlanResultResponse" in str(result["responses"])

    async def test_evaluation_declares_200_success(self, client: AsyncClient) -> None:
        response = await client.get("/openapi.json")
        schema = response.json()
        ev = schema["paths"]["/api/v1/evaluations"]["post"]
        assert "200" in ev["responses"]
        assert "EvaluationResponse" in str(ev["responses"])

    async def test_replan_declares_200_success(self, client: AsyncClient) -> None:
        response = await client.get("/openapi.json")
        schema = response.json()
        replan = schema["paths"]["/api/v1/replans"]["post"]
        assert "200" in replan["responses"]
        assert "ReplanResponse" in str(replan["responses"])

    async def test_knowledge_ingest_declares_202_success(self, client: AsyncClient) -> None:
        response = await client.get("/openapi.json")
        schema = response.json()
        ingest = schema["paths"]["/api/v1/admin/knowledge/ingest"]["post"]
        assert "202" in ingest["responses"]
        assert "IngestionAcceptedResponse" in str(ingest["responses"])

    async def test_evaluation_response_schemas_in_components(self, client: AsyncClient) -> None:
        response = await client.get("/openapi.json")
        schema = response.json()
        schemas = schema.get("components", {}).get("schemas", {})
        for name in ("EvaluationResponse", "EvaluationResult"):
            assert name in schemas, f"Missing evaluation schema: {name}"

    async def test_replan_schemas_in_components(self, client: AsyncClient) -> None:
        response = await client.get("/openapi.json")
        schema = response.json()
        schemas = schema.get("components", {}).get("schemas", {})
        for name in ("ReplanResponse", "ReplanProposal"):
            assert name in schemas, f"Missing replan schema: {name}"

    async def test_ingestion_success_schemas_in_components(self, client: AsyncClient) -> None:
        response = await client.get("/openapi.json")
        schema = response.json()
        schemas = schema.get("components", {}).get("schemas", {})
        for name in ("IngestionAcceptedResponse", "IngestionResult"):
            assert name in schemas, f"Missing ingestion schema: {name}"

    async def test_agent_progress_event_in_components(self, client: AsyncClient) -> None:
        response = await client.get("/openapi.json")
        schema = response.json()
        schemas = schema.get("components", {}).get("schemas", {})
        assert "AgentProgressEvent" in schemas, (
            "AgentProgressEvent must be in OpenAPI components for SSE clients"
        )

    async def test_no_internal_models_in_schemas(self, client: AsyncClient) -> None:
        response = await client.get("/openapi.json")
        schema = response.json()
        schemas = schema.get("components", {}).get("schemas", {})
        forbidden = {"Settings", "Config", "AdminToken", "DatabaseConnection"}
        found = [name for name in forbidden if name in schemas]
        assert not found, f"Internal models leaked into OpenAPI: {found}"
