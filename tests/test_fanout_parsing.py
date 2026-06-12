from __future__ import annotations

import json

import pytest

from app.services.fanout_engine import (
    LLMUnavailableError,
    build_prompt,
    generate_sub_queries,
    parse_sub_queries,
)

VALID_PAYLOAD = {
    "sub_queries": [
        {"type": "comparative", "query": "tool A vs tool B"},
        {"type": "feature_specific", "query": "tool with keyword clustering"},
        {"type": "use_case", "query": "tool for agencies at scale"},
        {"type": "trust_signals", "query": "tool reviews and case studies 2025"},
        {"type": "how_to", "query": "how to use the tool for SEO"},
        {"type": "definitional", "query": "what is AI SEO writing"},
    ]
}


def test_parse_clean_json():
    raw = json.dumps(VALID_PAYLOAD)
    subs = parse_sub_queries(raw)
    assert len(subs) == 6
    assert {s.type.value for s in subs} == {
        "comparative",
        "feature_specific",
        "use_case",
        "trust_signals",
        "how_to",
        "definitional",
    }


def test_parse_strips_markdown_fences():
    raw = "```json\n" + json.dumps(VALID_PAYLOAD) + "\n```"
    subs = parse_sub_queries(raw)
    assert len(subs) == 6


def test_parse_extracts_object_with_surrounding_prose():
    raw = "Sure! Here is your JSON:\n" + json.dumps(VALID_PAYLOAD) + "\nHope that helps!"
    subs = parse_sub_queries(raw)
    assert len(subs) == 6


def test_parse_drops_hallucinated_types_and_extra_fields():
    payload = {
        "sub_queries": [
            {"type": "comparative", "query": "a vs b", "confidence": 0.9, "id": 1},
            {"type": "made_up_type", "query": "should be dropped"},
            {"type": "how_to", "query": ""},
            {"type": "definitional", "query": "what is x"},
        ]
    }
    subs = parse_sub_queries(json.dumps(payload))

    assert len(subs) == 2
    assert {s.type.value for s in subs} == {"comparative", "definitional"}


def test_parse_invalid_json_raises():
    with pytest.raises((ValueError, json.JSONDecodeError)):
        parse_sub_queries("this is not json at all")


def test_generate_retries_then_succeeds():
    attempts = {"n": 0}

    def flaky_llm(prompt: str) -> str:
        attempts["n"] += 1
        if attempts["n"] < 3:
            return "not json"
        return json.dumps(VALID_PAYLOAD)

    subs = generate_sub_queries("best AI writing tool", llm_callable=flaky_llm)
    assert attempts["n"] == 3
    assert len(subs) == 6


def test_generate_raises_after_exhausting_retries(monkeypatch):

    import app.services.fanout_engine as fe

    monkeypatch.setattr(fe.time, "sleep", lambda *_: None)

    def always_bad(prompt: str) -> str:
        return "{ broken json"

    with pytest.raises(LLMUnavailableError) as exc:
        generate_sub_queries("anything", llm_callable=always_bad)
    assert "after" in exc.value.message.lower()


def test_prompt_mentions_all_six_types_and_json_rules():
    prompt = build_prompt("best CRM software")
    for t in ("comparative", "feature_specific", "use_case", "trust_signals", "how_to", "definitional"):
        assert t in prompt
    assert "JSON" in prompt
    assert "best CRM software" in prompt
