# PROMPT_LOG.md — Query Fan-Out Prompt Iteration

> Features created by **Muhammad Zubair**
> How the Feature 2 prompt evolved from a naive first draft to the defensive
> version shipped in `app/services/fanout_engine.py::build_prompt`.

---

## Draft 1 — the naive one-liner

```
Generate 12 search sub-queries for the query "{target_query}" across these types:
comparative, feature_specific, use_case, trust_signals, how_to, definitional.
Return them as JSON.
```

**What went wrong**
- **Format drift:** the model frequently wrapped the JSON in ```` ```json ```` fences
  and sometimes prefixed it with "Sure! Here are your sub-queries:". That breaks a naive
  `json.loads`.
- **Schema drift / hallucinated fields:** it added keys I never asked for — `id`,
  `intent`, `priority`, `notes` — which would have leaked straight into the API response.
- **Type imbalance:** "at least 2 per type" wasn't stated, so some runs returned 6
  `feature_specific` queries and zero `definitional`.
- **Ambiguous count:** "12" was sometimes interpreted loosely (8-10 returned).

---

## Draft 2 — added structure and rules

I added explicit rules and a strict key contract:

```
Decompose "{target_query}" into 12-15 sub-queries.
Cover all six types with at least 2 each: comparative, feature_specific,
use_case, trust_signals, how_to, definitional.
Return ONLY a JSON object with one key "sub_queries", an array of
{type, query} objects. No markdown.
```

**Better, but still imperfect**
- Format was right ~80% of the time, but markdown fences still showed up occasionally.
- Without a concrete example, the model sometimes guessed at the *shape* of each item
  (e.g. nesting `query` under a `text` field).
- "No extra fields" wasn't explicit enough — `confidence` scores still appeared sometimes.

---

## Final prompt — example-driven + hard constraints + defensive parsing

Three changes made it reliable:

1. **A concrete example using an UNRELATED topic** ("best project management software")
   so the model copies *structure*, not *content*. This single change eliminated most
   shape drift — the model now mirrors the example's exact `{"type": ..., "query": ...}`.
2. **Explicit prohibitions:** "Do NOT invent any other keys. Do NOT add ids, scores,
   explanations, or notes." plus "EXACTLY two string keys".
3. **Belt-and-braces at the API layer:** `response_format={"type": "json_object"}`
   on the Azure call, and a parser that strips fences, extracts the first balanced
   `{...}`, then **schema-validates each item and drops anything off-spec** instead of
   trusting the model. Unknown types and empty queries are silently dropped; if nothing
   valid survives, we retry.

The shipped system message also separates the *role* ("you are a query fan-out engine…
respond with a single valid JSON object and nothing else") from the *task* in the user
message, which further reduces chatty preambles.

See the exact final text in
[`app/services/fanout_engine.py`](app/services/fanout_engine.py) (`SYSTEM_PROMPT` and
`build_prompt`).

---

## How I handle the residual failure cases

| Failure | Handling |
|---------|----------|
| Markdown fences | Stripped before parsing |
| Prose around the JSON | First balanced `{...}` extracted |
| Hallucinated `type` values | Dropped during schema validation |
| Extra fields (`id`, `confidence`, …) | Ignored — only `type` + `query` are read |
| Fewer than expected sub-queries | Accepted if ≥1 valid; the prompt asks for 12-15 and the example anchors it. Future: a top-up call per missing type. |
| Completely invalid JSON | Retry up to 3× with exponential backoff → then `503 llm_unavailable` |

This is validated by mocked-LLM tests in `tests/test_fanout_parsing.py` (no live calls),
so the parsing/retry logic is provable without spending tokens.
