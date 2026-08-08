"""Deterministic fake evaluation workflow — never performs network I/O."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import uuid4

from ..schemas.evaluation import (
    EvaluationDimension,
    EvaluationLimitations,
    EvaluationRequest,
    EvaluationResponse,
    EvaluationResult,
    EvaluationVerdict,
)


class FakeEvaluationWorkflow:
    """Deterministic fake evaluator with configurable scenarios."""

    def __init__(self) -> None:
        self.call_count = 0
        self._scenario: str = "pass"

    def set_scenario(self, scenario: str) -> None:
        """Set the evaluation scenario: pass, revise, borderline, fail."""
        self._scenario = scenario

    async def evaluate(
        self,
        request: EvaluationRequest,
        context: object | None,
    ) -> EvaluationResponse:
        self.call_count += 1
        scenario = self._scenario

        if scenario == "pass":
            return self._make_pass(request.task_id)
        elif scenario == "revise":
            return self._make_revise(request.task_id)
        elif scenario == "borderline":
            return self._make_borderline(request.task_id)
        elif scenario == "invalid":
            # Returns an internally inconsistent result for testing
            return self._make_invalid(request.task_id)
        else:
            return self._make_pass(request.task_id)

    def _make_pass(self, task_id: str) -> EvaluationResponse:
        return EvaluationResponse(
            evaluation_id=f"eval_{uuid4().hex[:8]}",
            task_id=task_id,
            result=EvaluationResult(
                verdict=EvaluationVerdict.PASS,
                overall_score=0.85,
                dimensions=[
                    EvaluationDimension(criterion="Completeness", score=0.9, weight=0.5, feedback="All requirements met"),
                    EvaluationDimension(criterion="Quality", score=0.8, weight=0.5, feedback="Good quality work"),
                ],
                strengths=["Thorough completion", "Clear presentation"],
                issues=[],
                confidence=0.9,
                next_action="Proceed to the next available task",
            ),
            limitations=EvaluationLimitations(
                limitations=["Automated fake evaluation — no real AI analysis performed"]
            ),
            evaluated_at=datetime.now(UTC),
        )

    def _make_revise(self, task_id: str) -> EvaluationResponse:
        return EvaluationResponse(
            evaluation_id=f"eval_{uuid4().hex[:8]}",
            task_id=task_id,
            result=EvaluationResult(
                verdict=EvaluationVerdict.REVISE,
                overall_score=0.45,
                dimensions=[
                    EvaluationDimension(criterion="Completeness", score=0.3, weight=0.5, feedback="Missing key elements"),
                    EvaluationDimension(criterion="Quality", score=0.6, weight=0.5, feedback="Needs improvement"),
                ],
                strengths=["Started well"],
                issues=[{"severity": "major", "description": "Key elements missing", "suggestion": "Review requirements"}],  # type: ignore[arg-type]
                revision_instructions="Add the missing elements and resubmit with more detail.",
                confidence=0.85,
                next_action="Revise and resubmit",
            ),
            limitations=EvaluationLimitations(
                limitations=["Automated fake evaluation — no real AI analysis performed"]
            ),
            evaluated_at=datetime.now(UTC),
        )

    def _make_borderline(self, task_id: str) -> EvaluationResponse:
        return EvaluationResponse(
            evaluation_id=f"eval_{uuid4().hex[:8]}",
            task_id=task_id,
            result=EvaluationResult(
                verdict=EvaluationVerdict.PASS,
                overall_score=0.72,
                dimensions=[
                    EvaluationDimension(criterion="Completeness", score=0.7, weight=0.5, feedback="Barely complete"),
                    EvaluationDimension(criterion="Quality", score=0.74, weight=0.5, feedback="Acceptable"),
                ],
                strengths=["Requirements technically met"],
                issues=[],
                confidence=0.6,
                next_action="Proceed to the next available task",
            ),
            limitations=EvaluationLimitations(
                limitations=["Automated fake evaluation — no real AI analysis performed"]
            ),
            evaluated_at=datetime.now(UTC),
        )

    def _make_invalid(self, task_id: str) -> EvaluationResponse:
        """Returns an invalid result — score below threshold but verdict is PASS."""
        return EvaluationResponse(
            evaluation_id=f"eval_{uuid4().hex[:8]}",
            task_id=task_id,
            result=EvaluationResult(
                verdict=EvaluationVerdict.PASS,
                overall_score=0.55,
                dimensions=[
                    EvaluationDimension(criterion="Completeness", score=0.5, weight=0.5, feedback="Incomplete"),
                    EvaluationDimension(criterion="Quality", score=0.6, weight=0.5, feedback="Poor"),
                ],
                strengths=[],
                issues=[],
                confidence=0.9,
                next_action="Proceed",
            ),
            limitations=EvaluationLimitations(
                limitations=["Automated fake evaluation — no real AI analysis performed"]
            ),
            evaluated_at=datetime.now(UTC),
        )
