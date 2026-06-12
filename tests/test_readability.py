from __future__ import annotations

from app.services.aeo_checks.readability import (
    check_readability,
    _score_for_grade,
    top_complex_sentences,
)
from app.services.content_parser import parse_content


def _run(text: str):
    return check_readability(parse_content(text, force_html=False))


def test_passing_grade_in_target_band():
    text = (
        "The dog ran fast across the green park. A boy threw the red ball high. "
        "The dog jumped up and caught it in the air. Everyone clapped and cheered "
        "for the happy dog. It was a bright and sunny afternoon in the city."
    )
    result = _run(text)

    fk = result.details["fk_grade_level"]
    assert _score_for_grade(fk) == result.score
    assert result.details["target_range"] == "7-9"


def test_failing_overly_complex_text():
    text = (
        "The multifaceted epistemological ramifications of contemporary "
        "optimization methodologies necessitate a rigorous interdisciplinary "
        "examination of the syntactic and morphological complexities inherent "
        "within heterogeneous deployment architectures and infrastructural "
        "paradigms encountered throughout organizational transformation initiatives."
    )
    result = _run(text)
    assert result.details["fk_grade_level"] >= 12
    assert result.score == 0
    assert result.passed is False
    assert result.recommendation is not None


def test_score_ladder_boundaries():
    assert _score_for_grade(8) == 20
    assert _score_for_grade(7) == 20
    assert _score_for_grade(9) == 20
    assert _score_for_grade(6) == 14
    assert _score_for_grade(10) == 14
    assert _score_for_grade(5) == 8
    assert _score_for_grade(11) == 8
    assert _score_for_grade(4) == 0
    assert _score_for_grade(12) == 0


def test_complex_sentences_returns_top_three():
    text = (
        "I run. The cat sat on the mat near the door. "
        "Antidisestablishmentarianism characterizes incomprehensibly convoluted "
        "philosophical argumentation. We eat food every single day of the week."
    )
    top = top_complex_sentences(text, n=3)
    assert len(top) <= 3
    assert any("Antidisestablishment" in s for s in top)


def test_empty_content_scores_zero():
    result = _run("Hi.")
    assert result.score == 0
    assert result.passed is False
