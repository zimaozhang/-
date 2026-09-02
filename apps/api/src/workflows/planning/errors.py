"""Planning workflow errors."""



class PlanningError(Exception):
    """Base error for planning workflow failures."""

    def __init__(self, code: str, message: str = "", *, stage: str = "", retryable: bool = False) -> None:
        super().__init__(message or code)
        self.code = code
        self.message = message or code
        self.stage = stage
        self.retryable = retryable


class SafetyRejectionError(PlanningError):
    """Goal was rejected by the safety guard."""

    def __init__(self, reason: str, code: str = "UNSAFE_GOAL") -> None:
        super().__init__(code=code, message=reason, stage="safety_guard")


class AwaitingUserInputError(PlanningError):
    """Workflow paused at a ``clarify`` node, waiting for a user answer.

    Carries the ``thread_id`` the caller must pass to ``resume_plan``, plus the
    pending question (and its ``options``/``param_key``) so the UI can render it.
    """

    def __init__(
        self,
        thread_id: str,
        question: str,
        options: list[str] | None = None,
        param_key: str = "",
    ) -> None:
        super().__init__(code="AWAITING_USER_INPUT", message=question, stage="clarify")
        self.thread_id = thread_id
        self.question = question
        self.options = options or []
        self.param_key = param_key
