from __future__ import annotations

import re

from app.models.schemas import CheckResult
from app.services.aeo_checks.base import build_result
from app.services.content_parser import ParsedContent
from app.services.nlp import get_nlp

CHECK_ID = "direct_answer"
NAME = "Direct Answer Detection"
MAX_SCORE = 20

HEDGE_PHRASES = (
    "it depends",
    "may vary",
    "in some cases",
    "this varies",
    "generally speaking",
)


def _count_words(text: str) -> int:
    return len(re.findall(r"\b[\w'-]+\b", text))


def detect_hedge(text: str) -> bool:
    lowered = text.lower()
    return any(phrase in lowered for phrase in HEDGE_PHRASES)


def is_declarative(text: str) -> bool:
    text = text.strip()
    if not text:
        return False
    if text.endswith("?"):
        return False

    nlp = get_nlp()
    doc = nlp(text)


    sents = list(doc.sents)
    if not sents:
        return False
    sent = sents[0]

    has_subject = any(tok.dep_ in ("nsubj", "nsubjpass", "csubj", "csubjpass") for tok in sent)


    root = sent.root
    root_is_verb = root.pos_ in ("VERB", "AUX")
    any_verb = any(tok.pos_ in ("VERB", "AUX") for tok in sent)


    if not any(tok.pos_ for tok in sent):
        return _count_words(text) >= 3

    return has_subject and (root_is_verb or any_verb)


def _recommendation(word_count, declarative, has_hedge, score) -> str | None:
    if score == 20:
        return None
    if word_count == 0:
        return "No opening paragraph was detected. Add a direct, declarative answer of 60 words or fewer at the very top of your content."
    parts = []
    if word_count > 60:
        parts.append(
            f"Your opening paragraph is {word_count} words. Trim it to under 60 words with a direct, declarative answer."
        )
    if has_hedge:
        parts.append(
            "Remove hedging phrases (e.g. 'it depends', 'may vary') so the answer reads as a confident, direct statement."
        )
    if not declarative:
        parts.append(
            "Rewrite the opening as a complete declarative sentence (clear subject + verb), not a question or fragment."
        )
    return " ".join(parts) if parts else None


def check_direct_answer(content: ParsedContent) -> CheckResult:
    paragraph = (content.first_paragraph or "").strip()
    word_count = _count_words(paragraph)
    has_hedge = detect_hedge(paragraph)
    declarative = is_declarative(paragraph)


    if word_count == 0:
        score = 0
    elif word_count > 90:
        score = 0
    elif word_count > 60:
        score = 8
    elif declarative and not has_hedge:
        score = 20
    else:
        score = 12

    passed = score == MAX_SCORE
    recommendation = _recommendation(word_count, declarative, has_hedge, score)

    details = {
        "word_count": word_count,
        "threshold": 60,
        "is_declarative": declarative,
        "has_hedge_phrase": has_hedge,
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
