from __future__ import annotations

from typing import List

from app.models.schemas import CheckResult
from app.services.aeo_checks.base import build_result
from app.services.content_parser import ParsedContent

CHECK_ID = "htag_hierarchy"
NAME = "H-tag Hierarchy"
MAX_SCORE = 20


def _level(tag: str) -> int:
    return int(tag[1])


def find_violations(h_tags: List[str]) -> List[str]:
    violations: List[str] = []
    h_tags = [t.lower() for t in h_tags]

    h1_count = h_tags.count("h1")


    if h1_count == 0:
        violations.append("No <h1> tag found. Every page needs exactly one H1.")
    elif h1_count > 1:
        violations.append(
            f"Found {h1_count} <h1> tags. There should be exactly one H1 per page."
        )


    if "h1" in h_tags:
        first_h1_index = h_tags.index("h1")
        if first_h1_index > 0:
            before = h_tags[:first_h1_index]
            violations.append(
                f"{len(before)} heading(s) appear before the <h1>: {before}. The H1 should come first."
            )


    prev = None
    for tag in h_tags:
        lvl = _level(tag)
        if prev is not None and lvl > prev + 1:
            violations.append(
                f"Heading level skipped: <h{prev}> is followed by <{tag}> (jumped past <h{prev + 1}>)."
            )
        prev = lvl

    return violations


def check_htag_hierarchy(content: ParsedContent) -> CheckResult:
    h_tags = [t.lower() for t in content.h_tags]
    violations = find_violations(h_tags)
    missing_h1 = h_tags.count("h1") == 0

    if missing_h1 or len(violations) >= 3:
        score = 0
    elif len(violations) >= 1:
        score = 12
    else:
        score = 20

    passed = score == MAX_SCORE

    recommendation = None
    if not passed:
        if missing_h1:
            recommendation = (
                "Add a single <h1> as the page title, then nest sections with <h2> and <h3> in order without skipping levels."
            )
        else:
            recommendation = (
                "Fix the heading structure so levels descend one step at a time (H1 -> H2 -> H3) with exactly one H1 and nothing before it."
            )

    details = {
        "violations": violations,
        "h_tags_found": h_tags,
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
