from __future__ import annotations

import json
import re
import time
from typing import List, Optional

from app.config import get_settings
from app.models.schemas import (
    FanoutResponse,
    GapSummary,
    SubQuery,
    SubQueryType,
)
from app.services.gap_analyzer import analyze_gaps

VALID_TYPES = [t.value for t in SubQueryType]


class LLMUnavailableError(Exception):

    def __init__(self, message: str, detail: str = ""):
        super().__init__(message)
        self.message = message
        self.detail = detail


SYSTEM_PROMPT = (
    "You are a query fan-out engine for an AI search system. Your job is to "
    "decompose a user's target query into the sub-queries that an answer engine "
    "would internally generate to build a comprehensive answer. "
    "You must respond with a single valid JSON object and nothing else — no "
    "markdown, no code fences, no commentary."
)


def build_prompt(target_query: str) -> str:
    return f"""Decompose the following target query into 12 to 15 search sub-queries that an AI answer engine would generate.

TARGET QUERY: "{target_query}"

You MUST cover ALL SIX of these sub-query types, with AT LEAST 2 sub-queries per type:
1. "comparative"       - the topic versus alternatives or competitors
2. "feature_specific"  - a specific capability or feature focus
3. "use_case"          - a real-world application or scenario
4. "trust_signals"     - reviews, credibility, proof, case studies
5. "how_to"            - procedural / instructional
6. "definitional"      - conceptual / "what is" questions

STRICT OUTPUT RULES:
- Return ONE JSON object only. No prose, no markdown, no ```json fences.
- The object has exactly one key: "sub_queries".
- "sub_queries" is an array of 12 to 15 objects.
- Each object has EXACTLY two string keys: "type" and "query".
- "type" MUST be one of: comparative, feature_specific, use_case, trust_signals, how_to, definitional.
- Do NOT invent any other keys. Do NOT add ids, scores, explanations, or notes.
- Every "query" must be specific and natural, as a real user or engine would phrase it.

EXAMPLE (for the unrelated query "best project management software", showing FORMAT only):
{{
  "sub_queries": [
    {{"type": "comparative", "query": "Asana vs Trello vs Monday for small teams"}},
    {{"type": "comparative", "query": "project management software vs spreadsheets"}},
    {{"type": "feature_specific", "query": "project management tool with Gantt charts and time tracking"}},
    {{"type": "feature_specific", "query": "project management software with native mobile apps"}},
    {{"type": "use_case", "query": "project management software for remote marketing agencies"}},
    {{"type": "use_case", "query": "managing software sprints with project management tools"}},
    {{"type": "trust_signals", "query": "best rated project management software 2025 reviews"}},
    {{"type": "trust_signals", "query": "project management software customer case studies enterprise"}},
    {{"type": "how_to", "query": "how to set up a project board for a new team"}},
    {{"type": "how_to", "query": "how to track project deadlines automatically"}},
    {{"type": "definitional", "query": "what is project management software"}},
    {{"type": "definitional", "query": "what is a kanban workflow"}}
  ]
}}

Now produce the JSON for the TARGET QUERY above."""


def _strip_code_fences(text: str) -> str:
    text = text.strip()

    fence = re.match(r"^```(?:json)?\s*(.*?)\s*```$", text, re.DOTALL | re.IGNORECASE)
    if fence:
        return fence.group(1).strip()
    return text


def _extract_json_object(text: str) -> str:
    text = _strip_code_fences(text)
    start = text.find("{")
    if start == -1:
        raise ValueError("No JSON object found in model output.")
    depth = 0
    for i in range(start, len(text)):
        ch = text[i]
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return text[start : i + 1]
    raise ValueError("Unbalanced JSON object in model output.")


def parse_sub_queries(raw_text: str) -> List[SubQuery]:
    payload = json.loads(_extract_json_object(raw_text))

    if isinstance(payload, list):
        items = payload
    elif isinstance(payload, dict):
        items = payload.get("sub_queries", [])
    else:
        raise ValueError("Top-level JSON is neither object nor array.")

    if not isinstance(items, list) or not items:
        raise ValueError("'sub_queries' missing or empty.")

    sub_queries: List[SubQuery] = []
    for item in items:
        if not isinstance(item, dict):
            continue
        qtype = str(item.get("type", "")).strip().lower()
        query = str(item.get("query", "")).strip()
        if qtype not in VALID_TYPES or not query:
            continue
        sub_queries.append(SubQuery(type=SubQueryType(qtype), query=query))

    if not sub_queries:
        raise ValueError("No valid sub-queries after schema validation.")
    return sub_queries


def _call_azure(prompt: str) -> str:
    from openai import AzureOpenAI

    settings = get_settings()
    client = AzureOpenAI(
        api_key=settings.azure_api_key,
        api_version=settings.azure_api_version,
        azure_endpoint=settings.azure_endpoint,
    )
    completion = client.chat.completions.create(
        model=settings.azure_deployment,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
        temperature=0.4,
        response_format={"type": "json_object"},
    )
    return completion.choices[0].message.content or ""


def generate_sub_queries(
    target_query: str,
    llm_callable=None,
) -> List[SubQuery]:
    settings = get_settings()
    call = llm_callable or _call_azure
    prompt = build_prompt(target_query)

    last_detail = ""
    for attempt in range(1, settings.llm_max_retries + 1):
        try:
            raw = call(prompt)
            return parse_sub_queries(raw)
        except (json.JSONDecodeError, ValueError) as exc:
            last_detail = f"{type(exc).__name__} on attempt {attempt}"
        except Exception as exc:
            last_detail = f"{type(exc).__name__}: {exc} (attempt {attempt})"

        if attempt < settings.llm_max_retries:
            time.sleep(min(2 ** (attempt - 1), 8))

    raise LLMUnavailableError(
        "Fan-out generation failed. The LLM returned an invalid response after "
        f"{settings.llm_max_retries} retries.",
        detail=last_detail or "JSONDecodeError on final attempt",
    )


def _build_gap_summary(sub_queries: List[SubQuery]) -> GapSummary:
    total = len(sub_queries)
    covered = sum(1 for s in sub_queries if s.covered)
    covered_types = sorted({s.type.value for s in sub_queries if s.covered})
    missing_types = sorted({s.type.value for s in sub_queries if not s.covered})
    coverage_percent = round((covered / total) * 100) if total else 0
    return GapSummary(
        covered=covered,
        total=total,
        coverage_percent=coverage_percent,
        covered_types=covered_types,
        missing_types=missing_types,
    )


def run_fanout(
    target_query: str,
    existing_content: Optional[str] = None,
    llm_callable=None,
) -> FanoutResponse:
    settings = get_settings()
    sub_queries = generate_sub_queries(target_query, llm_callable=llm_callable)

    gap_summary: Optional[GapSummary] = None
    if existing_content and existing_content.strip():
        results = analyze_gaps(
            [s.query for s in sub_queries],
            existing_content,
            threshold=settings.similarity_threshold,
            model_name=settings.embedding_model,
        )
        for sub, (covered, sim) in zip(sub_queries, results):
            sub.covered = covered
            sub.similarity_score = sim
        gap_summary = _build_gap_summary(sub_queries)

    return FanoutResponse(
        target_query=target_query,
        model_used=settings.model_label,
        total_sub_queries=len(sub_queries),
        sub_queries=sub_queries,
        gap_summary=gap_summary,
    )
