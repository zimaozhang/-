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
