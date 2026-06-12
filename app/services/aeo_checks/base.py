from __future__ import annotations

from app.models.schemas import CheckResult


def build_result(
    *,
    check_id: str,
    name: str,
    passed: bool,
    score: int,
    max_score: int,
    details: dict,
    recommendation: str | None,
) -> CheckResult:
    return CheckResult(
        check_id=check_id,
        name=name,
        passed=passed,
        score=score,
        max_score=max_score,
        details=details,
        recommendation=recommendation,
    )
