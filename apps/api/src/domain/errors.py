"""Domain-layer errors. Pure, no FastAPI, no DB, no AI provider."""

from __future__ import annotations


class DomainError(ValueError):
    """Base error for domain rule violations."""

    def __init__(self, code: str, message: str = "") -> None:
        super().__init__(message or code)
        self.code = code
        self.message = message


class InvalidTaskTransitionError(DomainError):
    """Requested task transition violates the state machine."""

    def __init__(self, task_id: str, current: str, target: str) -> None:
        super().__init__(
            code="INVALID_TASK_TRANSITION",
            message=f"Task '{task_id}' cannot transition from '{current}' to '{target}'.",
        )


class TaskNotAvailableError(DomainError):
    """Task is not in a state that allows the requested operation."""

    def __init__(self, task_id: str, status: str) -> None:
        super().__init__(
            code="TASK_NOT_AVAILABLE",
            message=f"Task '{task_id}' is {status}, not available for this operation.",
        )


class EvaluationMismatchError(DomainError):
    """Evaluation does not match the expected task or attempt."""

    def __init__(self, task_id: str, detail: str = "") -> None:
        super().__init__(
            code="EVALUATION_MISMATCH",
            message=f"Evaluation mismatch for task '{task_id}'. {detail}".strip(),
        )


class InvalidEvaluationResultError(DomainError):
    """Evaluation result violates consistency rules."""

    def __init__(self, detail: str) -> None:
        super().__init__(code="INVALID_EVALUATION_RESULT", message=detail)


class InvalidReplanProposalError(DomainError):
    """Replan proposal violates domain rules."""

    def __init__(self, detail: str) -> None:
        super().__init__(code="INVALID_REPLAN_PROPOSAL", message=detail)


class PassedTaskModificationError(DomainError):
    """Attempted to modify a passed/completed task."""

    def __init__(self, task_id: str) -> None:
        super().__init__(
            code="PASSED_TASK_MODIFICATION",
            message=f"Cannot modify passed task '{task_id}'.",
        )


class NoActionableTaskError(DomainError):
    """Project has unfinished work but no available task."""

    def __init__(self, project_id: str = "") -> None:
        super().__init__(
            code="NO_ACTIONABLE_TASK",
            message=f"Project '{project_id}' has no actionable task." if project_id else "No actionable task.",
        )
