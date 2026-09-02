"""Real AI evaluation workflow — rubric-grounded and provider-neutral.

The server is stateless, so the client sends what to judge against
(``task_description`` + ``acceptance_criteria`` + ``rubric`` + optional
``spec_context``) inside :class:`~schemas.evaluation.EvaluationRequest`. This
workflow renders those into a single bounded ``generate_structured`` call,
then validates the AI result against the supplied rubric before returning it.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from typing import cast
from uuid import uuid4

from ..ai import AIProvider, Message, MessageRole, StructuredAIRequest
from ..domain.evaluation import validate_result_against_rubric
from ..schemas.evaluation import (
    EvaluationLimitations,
    EvaluationRequest,
    EvaluationResponse,
    EvaluationResult,
)
from ..tracing import trace_stage

EVALUATION_SYSTEM = """You are an expert technical reviewer. Judge a submission against its
acceptance criteria and rubric. Be strict and specific — a vibe coder will paste your
feedback back into their AI coding tool to fix gaps, so every issue must be concrete
and actionable.

Rules:
- Only judge against the acceptance criteria / rubric / spec provided. Do NOT invent
  requirements that are not listed.
- Every issue must reference a specific, checkable gap and say how to fix it.
- If the acceptance criteria are all met and the weighted score reaches the pass
  threshold, the verdict is "pass"; otherwise "revise".
- When a rubric is provided, your "dimensions" MUST use exactly the rubric's criteria
  (same names) and weights. Do NOT add, remove, or rename dimensions.
- Each dimension score must be a number in [0, 1].
- Weighted overall score = sum(score * weight) over dimensions.
- If verdict is "revise", "revision_instructions" is required.

Return ONLY a JSON object matching the required schema. Do not include markdown fences
or any other text."""

EVALUATION_USER = """Task description:
{task_description}

Acceptance criteria:
{acceptance_criteria}

Rubric (pass threshold and dimensions):
{rubric}

Product/technical spec slice (for context, when present):
{spec_context}

Submission to evaluate:
{submission}"""


def _render_submission(request: EvaluationRequest) -> str:
    return json.dumps(request.submission.model_dump(mode="json"), ensure_ascii=False, indent=2)


def _render_rubric(request: EvaluationRequest) -> str:
    if request.rubric is None:
        return "（无固定 rubric —— 依据验收标准自行拆分评分维度，权重需合计为 1.0）"
    dims = "\n".join(
        f"- {d.criterion} (weight={d.weight}): {d.description}"
        for d in request.rubric.dimensions
    )
    return f"pass_score={request.rubric.pass_score}\n{dims}"


def _render_criteria(request: EvaluationRequest) -> str:
    if not request.acceptance_criteria:
        return "（无明确验收标准 —— 依据任务描述判断是否完成）"
    return "\n".join(f"- {c}" for c in request.acceptance_criteria)


class AIEvaluationWorkflow:
    """Real AI evaluator implementing the ``EvaluationWorkflow`` protocol."""

    def __init__(self, provider: AIProvider) -> None:
        self._provider = provider
        self.call_count = 0

    async def evaluate(
        self,
        request: EvaluationRequest,
        context: object | None,
    ) -> EvaluationResponse:
        self.call_count += 1
        user_prompt = EVALUATION_USER.format(
            task_description=request.task_description or "（未提供任务描述）",
            acceptance_criteria=_render_criteria(request),
            rubric=_render_rubric(request),
            spec_context=request.spec_context or "（无）",
            submission=_render_submission(request),
        )

        generate = trace_stage("evaluate", self._provider.generate_structured)
        result = cast(
            EvaluationResult,
            await generate(
                StructuredAIRequest(
                    messages=[
                        Message(role=MessageRole.SYSTEM, content=EVALUATION_SYSTEM),
                        Message(role=MessageRole.USER, content=user_prompt),
                    ],
                ),
                EvaluationResult,
            ),
        )

        # Ground the AI output against the request-supplied rubric (dimension
        # names/weights must match, pass/score/blocker rules must hold).
        if request.rubric is not None:
            validate_result_against_rubric(request.rubric, result)

        return EvaluationResponse(
            evaluation_id=f"eval_{uuid4().hex[:8]}",
            task_id=request.task_id,
            result=result,
            limitations=EvaluationLimitations(
                automated=True,
                limitations=[
                    "AI evaluation is advisory; review critical decisions yourself.",
                ],
            ),
            evaluated_at=datetime.now(UTC),
        )


__all__ = ["AIEvaluationWorkflow"]
