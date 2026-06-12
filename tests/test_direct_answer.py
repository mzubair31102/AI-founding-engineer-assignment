from __future__ import annotations

from app.services.aeo_checks.direct_answer import check_direct_answer, detect_hedge
from app.services.content_parser import parse_content


def _run(text: str):
    return check_direct_answer(parse_content(text, force_html=False))


def test_passing_clean_direct_answer():
    text = "Answer Engine Optimization structures content so AI search engines extract clean, direct answers from the very first paragraph."
    result = _run(text)
    assert result.score == 20
    assert result.passed is True
    assert result.details["is_declarative"] is True
    assert result.details["has_hedge_phrase"] is False
    assert result.details["word_count"] <= 60


def test_failing_due_to_hedge_phrase():
    text = "It depends on your goals, but the tool can sometimes help with content."
    result = _run(text)
    assert result.details["has_hedge_phrase"] is True
    assert result.score == 12
    assert result.passed is False
    assert result.recommendation is not None


def test_failing_question_is_not_declarative():
    text = "What is Answer Engine Optimization and why does it matter for teams?"
    result = _run(text)
    assert result.details["is_declarative"] is False
    assert result.score == 12


def test_word_count_band_61_to_90():
    text = " ".join(["word"] * 75) + "."
    result = _run(text)
    assert 61 <= result.details["word_count"] <= 90
    assert result.score == 8


def test_word_count_over_90_scores_zero():
    text = " ".join(["word"] * 120) + "."
    result = _run(text)
    assert result.details["word_count"] > 90
    assert result.score == 0


def test_hedge_detection_helper():
    assert detect_hedge("This may vary across teams.") is True
    assert detect_hedge("This is a firm, direct statement.") is False
