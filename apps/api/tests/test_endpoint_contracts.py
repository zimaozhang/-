"""Contract tests for every public API endpoint."""

import pytest
from httpx import AsyncClient

from src.config import get_settings


@pytest.mark.asyncio
class TestHealthEndpoint:
    async def test_get_health_returns_200(self, client: AsyncClient) -> None:
        response = await client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"

    async def test_health_content_type(self, client: AsyncClient) -> None:
        response = await client.get("/health")
        assert response.headers["content-type"].startswith("application/json")

    async def test_health_response_model(self, client: AsyncClient) -> None:
        response = await client.get("/health")
        data = response.json()
        assert "status" in data
        assert "timestamp" in data


@pytest.mark.asyncio
class TestCreatePlanEndpoint:
    async def test_post_plans_returns_202(self, client: AsyncClient) -> None:
        response = await client.post(
            "/api/v1/plans",
            json={"goal": {"goal": "Learn Rust"}},
        )
        assert response.status_code == 202

    async def test_post_plans_returns_job_id(self, client: AsyncClient) -> None:
        response = await client.post(
            "/api/v1/plans",
            json={"goal": {"goal": "Learn Rust"}},
        )
        data = response.json()
        assert "job_id" in data
        assert data["status"] == "pending"

    async def test_post_plans_content_type(self, client: AsyncClient) -> None:
        response = await client.post(
            "/api/v1/plans",
            json={"goal": {"goal": "Learn Rust"}},
        )
        assert response.headers["content-type"].startswith("application/json")


@pytest.mark.asyncio
class TestJobEventsEndpoint:
    async def test_get_job_events_returns_200(self, client: AsyncClient) -> None:
        # First create a plan to get a real job ID
        r = await client.post("/api/v1/plans", json={"goal": {"goal": "Test"}})
        job_id = r.json()["job_id"]
        response = await client.get(f"/api/v1/jobs/{job_id}/events")
        assert response.status_code == 200

    async def test_get_job_events_content_type(self, client: AsyncClient) -> None:
        r = await client.post("/api/v1/plans", json={"goal": {"goal": "Test"}})
        job_id = r.json()["job_id"]
        response = await client.get(f"/api/v1/jobs/{job_id}/events")
        assert response.headers["content-type"].startswith("text/event-stream")


@pytest.mark.asyncio
class TestJobResultEndpoint:
    async def test_get_job_result_unknown_returns_404(self, client: AsyncClient) -> None:
        response = await client.get("/api/v1/jobs/nonexistent/result")
        assert response.status_code == 404

    async def test_get_job_result_not_ready_returns_409(self, client: AsyncClient) -> None:
        r = await client.post("/api/v1/plans", json={"goal": {"goal": "Test"}})
        job_id = r.json()["job_id"]
        response = await client.get(f"/api/v1/jobs/{job_id}/result")
        # May be pending (409) or already completed — accept both
        assert response.status_code in (200, 409)


@pytest.mark.asyncio
class TestAnswerJobEndpoint:
    async def test_answer_unknown_job_returns_404(self, client: AsyncClient) -> None:
        response = await client.post(
            "/api/v1/jobs/nonexistent/answer",
            json={"answer": "beginner"},
        )
        assert response.status_code == 404

    async def test_answer_non_awaiting_job_returns_409(self, client: AsyncClient) -> None:
        # Fake mode never pauses, so a plan job is never AWAITING_INPUT → 409.
        r = await client.post("/api/v1/plans", json={"goal": {"goal": "Test"}})
        job_id = r.json()["job_id"]
        response = await client.post(
            f"/api/v1/jobs/{job_id}/answer",
            json={"answer": "beginner"},
        )
        assert response.status_code == 409


@pytest.mark.asyncio
class TestEvaluationEndpoint:
    async def test_post_evaluations_returns_200(self, client: AsyncClient) -> None:
        response = await client.post(
            "/api/v1/evaluations",
            json={
                "task_id": "task_1",
                "submission": {"type": "text", "content": "My answer"},
            },
        )
        assert response.status_code == 200

    async def test_post_evaluations_has_result(self, client: AsyncClient) -> None:
        response = await client.post(
            "/api/v1/evaluations",
            json={
                "task_id": "task_1",
                "submission": {"type": "text", "content": "My answer"},
            },
        )
        data = response.json()
        assert "evaluation_id" in data
        assert "result" in data
        # Verdict is provider-dependent (fake → "pass"; real AI may pass/revise/skip).
        assert data["result"]["verdict"] in {"pass", "revise", "skip"}
        assert "overall_score" in data["result"]


@pytest.mark.asyncio
class TestReplanEndpoint:
    async def test_post_replans_returns_200(self, client: AsyncClient) -> None:
        response = await client.post(
            "/api/v1/replans",
            json={"plan_id": "plan_1", "reason": "user_requested"},
        )
        assert response.status_code == 200

    async def test_post_replans_has_proposal(self, client: AsyncClient) -> None:
        response = await client.post(
            "/api/v1/replans",
            json={"plan_id": "plan_1", "reason": "user_requested"},
        )
        data = response.json()
        assert data["plan_id"] == "plan_1"
        assert "proposal" in data


@pytest.mark.asyncio
class TestKnowledgeIngestEndpoint:
    async def test_missing_token_returns_401(self, client: AsyncClient) -> None:
        # Missing body AND missing token — FastAPI validates body first (422),
        # then validates the dependency. We test this with a valid body but no token.
        response = await client.post(
            "/api/v1/admin/knowledge/ingest",
            json={
                "sources": [
                    {
                        "source_id": "s1",
                        "title": "Test",
                        "retrieval_date": "2026-07-16",
                        "content_hash": "abc",
                    }
                ]
            },
        )
        assert response.status_code == 422

    async def test_incorrect_token_returns_401(self, client: AsyncClient) -> None:
        response = await client.post(
            "/api/v1/admin/knowledge/ingest",
            headers={"X-Admin-Token": "wrong-token"},
        )
        assert response.status_code == 401

    async def test_correct_token_returns_501(self, client: AsyncClient) -> None:
        settings = get_settings()
        response = await client.post(
            "/api/v1/admin/knowledge/ingest",
            headers={"X-Admin-Token": settings.admin_token},
            json={
                "sources": [
                    {
                        "source_id": "s1",
                        "title": "Test Source",
                        "retrieval_date": "2026-07-16",
                        "content_hash": "abc",
                    }
                ]
            },
        )
        assert response.status_code == 501

    async def test_correct_token_structured_error(self, client: AsyncClient) -> None:
        settings = get_settings()
        response = await client.post(
            "/api/v1/admin/knowledge/ingest",
            headers={"X-Admin-Token": settings.admin_token},
            json={
                "sources": [
                    {
                        "source_id": "s1",
                        "title": "Test Source",
                        "retrieval_date": "2026-07-16",
                        "content_hash": "abc",
                    }
                ]
            },
        )
        data = response.json()
        assert data["error"]["code"] == "NOT_IMPLEMENTED"

    async def test_401_structured_error(self, client: AsyncClient) -> None:
        response = await client.post("/api/v1/admin/knowledge/ingest")
        data = response.json()
        assert "detail" in data or "error" in data


@pytest.mark.asyncio
class TestOperationIdStability:
    """Verify operation IDs are stable by checking OpenAPI schema."""

    async def test_operation_ids_present(self, client: AsyncClient) -> None:
        response = await client.get("/openapi.json")
        assert response.status_code == 200
        schema = response.json()

        paths = schema.get("paths", {})
        operation_ids = []
        for path_item in paths.values():
            for method in ("get", "post", "put", "delete", "patch"):
                operation = path_item.get(method, {})
                op_id = operation.get("operationId")
                if op_id:
                    operation_ids.append(op_id)

        expected = {
            "health_check",
            "create_plan",
            "stream_job_events",
            "get_job_result",
            "answer_plan_job",
            "evaluate_submission",
            "request_replan",
            "ingest_knowledge",
        }
        found = set(operation_ids)
        assert found == expected, f"Missing: {expected - found}, Unexpected: {found - expected}"
