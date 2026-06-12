from __future__ import annotations

from typing import Callable, List

from app.models.schemas import AEOAnalyzeResponse, CheckResult
from app.services.aeo_checks import direct_answer, htag_hierarchy, readability
from app.services.content_parser import ParsedContent


Check = Callable[[ParsedContent], CheckResult]


CHECKS: List[Check] = [
    direct_answer.check_direct_answer,
    htag_hierarchy.check_htag_hierarchy,
    readability.check_readability,
]

MAX_RAW_SCORE = (
    direct_answer.MAX_SCORE + htag_hierarchy.MAX_SCORE + readability.MAX_SCORE
)


def score_band(aeo_score: int) -> str:
    if aeo_score >= 85:
        return "AEO Optimized"
    if aeo_score >= 65:
        return "Needs Improvement"
    if aeo_score >= 40:
        return "Significant Gaps"
    return "Not AEO Ready"


def run_pipeline(content: ParsedContent) -> AEOAnalyzeResponse:
    results: List[CheckResult] = [check(content) for check in CHECKS]
    raw = sum(r.score for r in results)
    aeo_score = round((raw / MAX_RAW_SCORE) * 100) if MAX_RAW_SCORE else 0
    return AEOAnalyzeResponse(
        aeo_score=aeo_score,
        band=score_band(aeo_score),
        checks=results,
    )
