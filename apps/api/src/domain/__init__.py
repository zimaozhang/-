"""DoneAI domain layer — pure, no FastAPI, no DB, no AI provider."""

from .errors import (
    DomainError,
    EvaluationMismatchError,
    InvalidEvaluationResultError,
    InvalidReplanProposalError,
    InvalidTaskTransitionError,
    NoActionableTaskError,
    PassedTaskModificationError,
    TaskNotAvailableError,
)
from .evaluation import validate_evaluation_consistency, validate_result_against_rubric
from .progress import compute_progress, derive_project_status, select_current_task
from .replan import apply_replan_proposal, validate_replan_proposal
from .state_machine import (
    apply_evaluation,
    recompute_availability,
    start_task,
    submit_task,
    validate_project_state,
)

__all__ = [
    "DomainError",
    "EvaluationMismatchError",
    "InvalidEvaluationResultError",
    "InvalidReplanProposalError",
    "InvalidTaskTransitionError",
    "NoActionableTaskError",
    "PassedTaskModificationError",
    "TaskNotAvailableError",
    "apply_evaluation",
    "compute_progress",
    "derive_project_status",
    "recompute_availability",
    "select_current_task",
    "start_task",
    "submit_task",
    "validate_evaluation_consistency",
    "validate_result_against_rubric",
    "validate_project_state",
    "validate_replan_proposal",
    "apply_replan_proposal",
]
