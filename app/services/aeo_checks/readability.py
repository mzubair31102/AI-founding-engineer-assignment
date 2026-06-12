from __future__ import annotations

import re
from typing import List

import textstat

from app.models.schemas import CheckResult
from app.services.aeo_checks.base import build_result
from app.services.content_parser import ParsedContent
from app.services.nlp import get_nlp

CHECK_ID = "readability"
NAME = "Snippet Readability"
MAX_SCORE = 20
TARGET_RANGE = "7-9"


def _split_sentences(text: str) -> List[str]:
    nlp = get_nlp()
    doc = nlp(text)
    sents = [s.text.strip() for s in doc.sents if s.text.strip()]
    if sents:
        return sents

    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]


def _complexity(sentence: str) -> float:
    words = re.findall(r"\b[\w'-]+\b", sentence)
    if not words:
        return 0.0
    syllables = sum(textstat.syllable_count(w) for w in words)
    return syllables / len(words)


def top_complex_sentences(text: str, n: int = 3) -> List[str]:
    sentences = _split_sentences(text)

    candidates = [s for s in sentences if len(s.split()) >= 4] or sentences
    ranked = sorted(candidates, key=_complexity, reverse=True)
    return ranked[:n]


def _score_for_grade(fk: float) -> int:
    rounded = round(fk)
    if 7 <= rounded <= 9:
        return 20
    if rounded in (6, 10):
        return 14
    if rounded in (5, 11):
        return 8
    return 0


def check_readability(content: ParsedContent) -> CheckResult:
    text = (content.clean_text or "").strip()

    if len(text.split()) < 5:
        details = {
            "fk_grade_level": 0.0,
            "target_range": TARGET_RANGE,
            "complex_sentences": [],
        }
        return build_result(
            check_id=CHECK_ID,
            name=NAME,
            passed=False,
            score=0,
            max_score=MAX_SCORE,
            details=details,
            recommendation="Not enough text to assess readability. Provide a full content body.",
        )

    fk = float(textstat.flesch_kincaid_grade(text))
    score = _score_for_grade(fk)
    complex_sentences = top_complex_sentences(text, n=3)
    passed = score == MAX_SCORE

    recommendation = None
    if not passed:
        rounded = round(fk)
        if rounded >= 10:
            recommendation = (
                f"Content reads at Grade {fk:.1f}. Shorten sentences and replace technical jargon with plain language to reach Grade 7-9."
            )
        elif rounded <= 6:
            recommendation = (
                f"Content reads at Grade {fk:.1f} — too simple to read as credible. Add a little more specificity and varied sentence structure to reach Grade 7-9."
            )
        else:
            recommendation = (
                f"Content reads at Grade {fk:.1f}. Aim for the Grade 7-9 band for the best AI answer extraction."
            )

    details = {
        "fk_grade_level": round(fk, 1),
        "target_range": TARGET_RANGE,
        "complex_sentences": complex_sentences,
    }
    return build_result(
        check_id=CHECK_ID,
        name=NAME,
        passed=passed,
        score=score,
        max_score=MAX_SCORE,
        details=details,
        recommendation=recommendation,
    )
