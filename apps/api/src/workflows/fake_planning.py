"""Deterministic fake planning workflow — never performs network I/O.

Generates a realistic multi-stage plan for a fixed set of goal categories.
"""

from __future__ import annotations

from datetime import UTC, datetime

from ..schemas.plan import (
    CreatePlanRequest,
    DefinitionOfDone,
    EvaluationRubric,
    GoalCategory,
    NormalizedGoal,
    ProjectPlan,
    ProjectStatus,
    RubricDimension,
    Stage,
    SubmissionType,
    TaskNode,
    TaskStatus,
)


def _make_plan(goal: str, category: GoalCategory) -> ProjectPlan:
    """Build a deterministic fake plan based on category."""
    plan_id = "plan_fake_001"
    now = datetime.now(UTC)

    stages: list[Stage]
    tasks: list[TaskNode]

    if category == GoalCategory.PROGRAMMING:
        stages = [
            Stage(id="stage_1", title="Setup & Planning", description="Project setup and design", order=0),
            Stage(id="stage_2", title="Core Implementation", description="Build the main features", order=1),
            Stage(id="stage_3", title="Testing & Polish", description="Test, review, and finalize", order=2),
        ]
        tasks = [
            _make_task("task_1", "stage_1", "Define project scope and requirements", [], SubmissionType.TEXT, 30),
            _make_task("task_2", "stage_1", "Set up development environment", ["task_1"], SubmissionType.CHECKLIST, 20),
            _make_task("task_3", "stage_2", "Implement core functionality", ["task_2"], SubmissionType.CODE, 120),
            _make_task("task_4", "stage_2", "Write unit tests", ["task_3"], SubmissionType.CODE, 60),
            _make_task("task_5", "stage_3", "Code review and refactor", ["task_4"], SubmissionType.TEXT, 45),
            _make_task("task_6", "stage_3", "Documentation and final polish", ["task_5"], SubmissionType.MARKDOWN, 30),
        ]
    elif category == GoalCategory.WRITING:
        stages = [
            Stage(id="stage_1", title="Research & Outline", description="Gather material and structure", order=0),
            Stage(id="stage_2", title="Drafting", description="Write the first draft", order=1),
            Stage(id="stage_3", title="Revision", description="Edit and finalize", order=2),
        ]
        tasks = [
            _make_task("task_1", "stage_1", "Research topic and gather sources", [], SubmissionType.TEXT, 60),
            _make_task("task_2", "stage_1", "Create detailed outline", ["task_1"], SubmissionType.MARKDOWN, 30),
            _make_task("task_3", "stage_2", "Write first draft", ["task_2"], SubmissionType.MARKDOWN, 120),
            _make_task("task_4", "stage_3", "Self-edit and revise", ["task_3"], SubmissionType.MARKDOWN, 45),
            _make_task("task_5", "stage_3", "Final proofread and format", ["task_4"], SubmissionType.TEXT, 30),
        ]
    else:  # general / learning / content_creation / personal_digital_project
        stages = [
            Stage(id="stage_1", title="Planning", description="Define what success looks like", order=0),
            Stage(id="stage_2", title="Execution", description="Do the work", order=1),
            Stage(id="stage_3", title="Review", description="Verify and wrap up", order=2),
        ]
        tasks = [
            _make_task("task_1", "stage_1", "Define clear objectives and success criteria", [], SubmissionType.TEXT, 20),
            _make_task("task_2", "stage_1", "Break down into concrete steps", ["task_1"], SubmissionType.TEXT, 15),
            _make_task("task_3", "stage_2", "Complete first milestone", ["task_2"], SubmissionType.TEXT, 60),
            _make_task("task_4", "stage_2", "Complete remaining work", ["task_3"], SubmissionType.TEXT, 90),
            _make_task("task_5", "stage_3", "Review outcomes against objectives", ["task_4"], SubmissionType.TEXT, 30),
        ]

    return ProjectPlan(
        id=plan_id,
        normalized_goal=NormalizedGoal(
            original=goal,
            normalized=goal,
            category=category,
        ),
        definition_of_done=DefinitionOfDone(
            statement="All tasks completed and verified",
            measurable_indicators=["All acceptance criteria met"],
        ),
        stages=stages,
        tasks=tasks,
        created_at=now,
        updated_at=now,
        status=ProjectStatus.DRAFT,
    )


def _make_task(
    task_id: str,
    stage_id: str,
    title: str,
    dependencies: list[str],
    submission_type: SubmissionType,
    effort_minutes: int,
) -> TaskNode:
    rubric = EvaluationRubric(
        dimensions=[
            RubricDimension(criterion="Completeness", weight=0.5, description="All requirements met"),
            RubricDimension(criterion="Quality", weight=0.5, description="Work meets quality standards"),
        ],
        pass_score=0.7,
    )
    return TaskNode(
        id=task_id,
        stage_id=stage_id,
        title=title,
        description=title,
        dependencies=dependencies,
        estimated_effort_minutes=effort_minutes,
        submission_type=submission_type,
        acceptance_criteria=["Criteria met as described in task"],
        evaluation_rubric=rubric,
        status=TaskStatus.LOCKED,
    )


class FakePlanningWorkflow:
    """Deterministic fake planner. Category-based fixture selection."""

    def __init__(self) -> None:
        self.call_count = 0

    async def create_plan(
        self,
        request: CreatePlanRequest,
        context: object | None,
    ) -> ProjectPlan:
        self.call_count += 1
        category = request.goal.category or GoalCategory.GENERAL_PLANNING
        plan = _make_plan(request.goal.goal, category)
        # Recompute availability so at least one task is available
        from ..domain.state_machine import recompute_availability

        return recompute_availability(plan)

    async def resume_plan(self, thread_id: str, answer: str) -> ProjectPlan:
        """Fake workflow never pauses for clarification."""
        raise NotImplementedError("Fake planning workflow does not pause for user input.")
