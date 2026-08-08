"""Tests for common API models."""


from src.schemas.common import (
    AgentProgressEvent,
    ApiErrorCode,
    ApiErrorDetail,
    ApiErrorResponse,
    HealthResponse,
    JobStatus,
    ValidationIssue,
)


class TestHealthResponse:
    def test_defaults(self) -> None:
        resp = HealthResponse()
        assert resp.status == "ok"

    def test_custom_status(self) -> None:
        resp = HealthResponse(status="degraded")
        assert resp.status == "degraded"


class TestApiErrorResponse:
    def test_structured_error(self) -> None:
        resp = ApiErrorResponse(
            error=ApiErrorDetail(
                code=ApiErrorCode.NOT_IMPLEMENTED,
                message="Not implemented.",
                retryable=False,
            )
        )
        assert resp.error.code == ApiErrorCode.NOT_IMPLEMENTED
        assert resp.error.message == "Not implemented."
        assert resp.error.retryable is False
        assert len(resp.request_id) == 12

    def test_error_with_validation_issues(self) -> None:
        resp = ApiErrorResponse(
            error=ApiErrorDetail(
                code=ApiErrorCode.VALIDATION_ERROR,
                message="Validation failed.",
                retryable=False,
                details=[
                    ValidationIssue(field="goal", code="missing_field", message="Goal is required."),
                ],
            )
        )
        assert len(resp.error.details) == 1
        assert resp.error.details[0].field == "goal"


class TestAgentProgressEvent:
    def test_valid_event(self) -> None:
        event = AgentProgressEvent(
            event="job_started",
            message="Starting plan generation.",
        )
        assert event.event == "job_started"
        assert event.message == "Starting plan generation."

    def test_event_with_data(self) -> None:
        event = AgentProgressEvent(
            event="job_completed",
            message="Plan generated.",
            data={"task_count": 5},
        )
        assert event.data == {"task_count": 5}


class TestJobStatus:
    def test_enum_values(self) -> None:
        assert JobStatus.PENDING == "pending"
        assert JobStatus.RUNNING == "running"
        assert JobStatus.COMPLETED == "completed"
        assert JobStatus.FAILED == "failed"
        assert JobStatus.CANCELLED == "cancelled"


class TestApiErrorCode:
    def test_not_implemented(self) -> None:
        assert ApiErrorCode.NOT_IMPLEMENTED == "NOT_IMPLEMENTED"

    def test_unauthorized(self) -> None:
        assert ApiErrorCode.UNAUTHORIZED == "UNAUTHORIZED"
