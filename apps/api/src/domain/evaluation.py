"""Evaluation consistency validation — pure domain rules."""

from __future__ import annotations

from ..schemas.evaluation import EvaluationResult, EvaluationVerdict
from ..schemas.plan import EvaluationRubric, TaskNode
from .errors import InvalidEvaluationResultError


def validate_result_against_rubric(
    rubric: EvaluationRubric,
    evaluation: EvaluationResult,
) -> None:
    """Validate that an evaluation result is internally consistent with a rubric.

    Pure and rubric-first: callers that only have a request-supplied rubric (the
    real AI evaluator) can reuse this without a ``TaskNode``.

    Raises InvalidEvaluationResultError if the result cannot be accepted.
    """
    # 1. Score within range
    lo, hi = rubric.scoring_range
    if evaluation.overall_score < lo or evaluation.overall_score > hi:
        raise InvalidEvaluationResultError(
            f"Score {evaluation.overall_score} outside allowed range [{lo}, {hi}]"
        )

    # 2. Pass requires score >= pass_score
    if evaluation.verdict == EvaluationVerdict.PASS and evaluation.overall_score < rubric.pass_score:
        raise InvalidEvaluationResultError(
            f"Pass verdict but score {evaluation.overall_score} below pass threshold {rubric.pass_score}"
        )

    # 3. Pass + unresolved mandatory issues is rejected
    if evaluation.verdict == EvaluationVerdict.PASS:
        blockers = [i for i in evaluation.issues if i.severity == "blocker"]
        if blockers:
            raise InvalidEvaluationResultError(
                f"Pass verdict with {len(blockers)} unresolved blocker issue(s)"
            )

    # 4. Revision requires instructions
    if evaluation.verdict == EvaluationVerdict.REVISE and not evaluation.revision_instructions:
        raise InvalidEvaluationResultError("Revise verdict requires revision_instructions")

    # 5. Pass with revision next_action is inconsistent
    if evaluation.verdict == EvaluationVerdict.PASS and evaluation.next_action:
        if "revise" in evaluation.next_action.lower() or "resubmit" in evaluation.next_action.lower():
            raise InvalidEvaluationResultError(
                f"Pass verdict inconsistent with next_action '{evaluation.next_action}'"
            )

    # 6. Hard requirements check — must have all rubric dimensions covered
    rubric_criteria = {d.criterion for d in rubric.dimensions}
    eval_criteria = {d.criterion for d in evaluation.dimensions}
    if rubric_criteria != eval_criteria:
        missing = rubric_criteria - eval_criteria
        extra = eval_criteria - rubric_criteria
        msg_parts = []
        if missing:
            msg_parts.append(f"missing criteria: {missing}")
        if extra:
            msg_parts.append(f"unexpected criteria: {extra}")
        raise InvalidEvaluationResultError("Dimension mismatch: " + "; ".join(msg_parts))

    # 7. Confidence within range
    if evaluation.confidence < 0.0 or evaluation.confidence > 1.0:
        raise InvalidEvaluationResultError(
            f"Confidence {evaluation.confidence} outside [0, 1]"
        )


def validate_evaluation_consistency(
    task: TaskNode,
    evaluation: EvaluationResult,
    task_id: str,
) -> None:
    """Validate that an evaluation result is internally consistent with the task rubric.

    Raises InvalidEvaluationResult if the result cannot be accepted.
    """
    validate_result_against_rubric(task.evaluation_rubric, evaluation)
