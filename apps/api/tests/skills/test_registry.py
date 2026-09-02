"""Tests for skill registry routing and progressive disclosure."""

from src.skills.registry import get_registry


class TestSkillRouting:
    def test_routes_by_category(self) -> None:
        reg = get_registry()
        assert reg.route("programming").name == "programming-path"
        assert reg.route("learning").name == "learning-path"
        assert reg.route("writing").name == "writing-path"
        assert reg.route("vibe_coding").name == "vibe-coding"

    def test_returns_none_for_unmapped_category(self) -> None:
        reg = get_registry()
        assert reg.route("general_planning") is None
        assert reg.route("content_creation") is None
        assert reg.route("personal_digital_project") is None

    def test_summary_excludes_full_prompt(self) -> None:
        """Progressive disclosure: routing summaries must not carry full prompts."""
        skill = get_registry().get("programming-path")
        summary = skill.summary()
        assert "system_prompt" not in summary
        assert "stage_templates" not in summary
        assert "name" in summary
        assert "when_to_use" in summary

    def test_param_question_specs_are_structured(self) -> None:
        """Clarify node needs param_key + question + options per asked param."""
        skill = get_registry().get("programming-path")
        specs = skill.param_question_specs()

        assert [s["param_key"] for s in specs] == [
            "language", "level", "hours_per_week", "goal_outcome",
        ]
        # enum params carry their values as options; free-text params do not
        level = next(s for s in specs if s["param_key"] == "level")
        assert level["options"] == ["beginner", "intermediate", "advanced"]
        language = next(s for s in specs if s["param_key"] == "language")
        assert language["options"] == []
        assert all(s["question"] for s in specs)

    def test_vibe_coding_param_question_specs(self) -> None:
        """Vibe-coding interview drives the spec generator's clarification step."""
        skill = get_registry().get("vibe-coding")
        specs = skill.param_question_specs()
        assert [s["param_key"] for s in specs] == [
            "target_user", "platform", "data_storage", "mvp_scope", "stack_preference",
        ]
        # every question must explain *why* it matters (the interview's value prop)
        assert all("（" in s["question"] or "(" in s["question"] for s in specs)
        assert all(s["question"] for s in specs)
