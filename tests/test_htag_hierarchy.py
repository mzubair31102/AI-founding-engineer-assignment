from __future__ import annotations

from app.services.aeo_checks.htag_hierarchy import check_htag_hierarchy, find_violations
from app.services.content_parser import parse_content


def _run_html(html: str):
    return check_htag_hierarchy(parse_content(html, force_html=True))


def test_passing_valid_hierarchy():
    html = "<h1>Title</h1><h2>Section</h2><h3>Sub</h3><h2>Section 2</h2>"
    result = _run_html(html)
    assert result.score == 20
    assert result.passed is True
    assert result.details["violations"] == []
    assert result.details["h_tags_found"] == ["h1", "h2", "h3", "h2"]


def test_failing_missing_h1():
    html = "<h2>Section</h2><h3>Sub</h3>"
    result = _run_html(html)
    assert result.score == 0
    assert result.passed is False
    assert any("h1" in v.lower() for v in result.details["violations"])


def test_skipped_level_single_violation():
    html = "<h1>Title</h1><h3>Sub</h3>"
    result = _run_html(html)
    assert result.score == 12
    assert len(result.details["violations"]) == 1


def test_heading_before_h1_is_violation():
    violations = find_violations(["h2", "h1", "h2"])
    assert any("before" in v.lower() for v in violations)


def test_three_or_more_violations_scores_zero():

    tags = ["h3", "h1", "h1", "h4"]
    violations = find_violations(tags)
    assert len(violations) >= 3
    result = check_htag_hierarchy(parse_content("", force_html=True))
    assert result.score == 0
