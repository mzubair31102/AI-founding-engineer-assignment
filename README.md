# AEGIS — AEO Content Scorer & Query Fan-Out Engine

> Features created by **Muhammad Zubair**
> A Python/FastAPI service implementing two AI-powered features from the AEGIS assignment:
> **Feature 1 — AEO Content Scorer** (modular NLP pipeline) and
> **Feature 2 — Query Fan-Out Engine** (LLM prompt engineering + semantic gap analysis).

---

## ✅ What's included

| Area | Status |
|------|--------|
| `POST /api/aeo/analyze` (3 NLP checks → 0-100 score) | ✅ Complete |
| `POST /api/fanout/generate` (LLM fan-out + embedding gap analysis) | ✅ Complete |
| Defensive JSON parsing + retry/backoff on the LLM | ✅ Complete |
| Unit tests for all 3 AEO checks + mocked-LLM parsing tests | ✅ 24 tests passing |
| Simple web UI (pre-filled examples, one-click load) | ✅ `frontend/` |
| Prompt iteration log | ✅ [PROMPT_LOG.md](PROMPT_LOG.md) |

---

## 🚀 Run it locally

### Prerequisites
- Python 3.11+ (developed and verified on **Python 3.12.7**, Windows)
- The repo already contains a populated `.env` with the provided Azure OpenAI credentials.

### 1. Create the environment & install dependencies

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip

# torch (CPU build) — installed first for reliability
.\.venv\Scripts\python.exe -m pip install torch --index-url https://download.pytorch.org/whl/cpu

# everything else
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

# spaCy English model (en_core_web_sm; en_core_web_lg is auto-preferred if present)
.\.venv\Scripts\python.exe -m spacy download en_core_web_sm
```

On macOS/Linux use `.venv/bin/python` instead of `.\.venv\Scripts\python.exe`.

### 2. Start the server (backend + frontend together)

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Then open:

| URL | What |
|-----|------|
| **http://127.0.0.1:8000/** | The web UI (Feature 1 & Feature 2) |
| http://127.0.0.1:8000/docs | Swagger / OpenAPI docs |
| http://127.0.0.1:8000/api/health | Health + config check |

The first fan-out request with content downloads the `all-MiniLM-L6-v2` embedding
model (~90 MB) once; subsequent calls are fast.

### 3. Run the tests

```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

---

## 🔑 Environment variables

All configuration lives in `.env` (see [.env.example](.env.example)). `.env` is git-ignored.

| Variable | Purpose | Default |
|----------|---------|---------|
| `AZURE_OPENAI_ENDPOINT` | Azure OpenAI resource endpoint | — |
| `AZURE_OPENAI_DEPLOYMENT` | Chat model deployment name | — |
| `AZURE_OPENAI_API_VERSION` | API version | `2025-01-01-preview` |
| `AZURE_OPENAI_API_KEY` | API key | — |
| `EMBEDDING_MODEL` | sentence-transformers model | `all-MiniLM-L6-v2` |
| `SIMILARITY_THRESHOLD` | Coverage cutoff for gap analysis | `0.72` |
| `LLM_MAX_RETRIES` | Fan-out retry attempts | `3` |

> If the Azure variables are missing, `/api/fanout/generate` returns a clean
> `503 llm_unavailable` instead of crashing. Feature 1 needs no API key.

---

## 🏗️ Architecture & design

```
app/
├── main.py                  # FastAPI app, CORS, serves the frontend
├── config.py                # .env-backed settings (singleton)
├── api/
│   ├── aeo.py               # POST /api/aeo/analyze
│   └── fanout.py            # POST /api/fanout/generate
├── models/schemas.py        # All Pydantic request/response models
└── services/
    ├── content_parser.py    # URL fetch + HTML/text parse + boilerplate strip
    ├── nlp.py               # Lazy, cached spaCy loader (lg → sm → blank)
    ├── aeo_checks/
    │   ├── base.py          # BaseCheck abstract class
    │   ├── direct_answer.py # Check A
    │   ├── htag_hierarchy.py# Check B
    │   ├── readability.py   # Check C
    │   └── __init__.py      # Pipeline + score aggregation/bands
    ├── fanout_engine.py     # Prompt, Azure call, retry, JSON validation
    └── gap_analyzer.py      # Embeddings + cosine similarity
frontend/                    # Static single-page UI (HTML/CSS/JS)
tests/                       # pytest suites
```

**Why this shape?** Each AEO check is a plain function registered in a single
`CHECKS` list, so adding a fourth check is a one-line change and every
check is independently unit-testable without the web layer.

### Concurrency model
spaCy and sentence-transformers are **CPU-bound**; the Azure call is **I/O-bound**.
The endpoints are declared `async` so FastAPI keeps the event loop responsive for
the I/O-bound LLM request. The CPU-bound NLP work is fast for single documents, so
it runs inline; for high throughput I'd move spaCy/embedding work to a thread/process
pool (`run_in_threadpool`) or a task queue — noted as future work below.

---

## 🧠 Key engineering decisions (the assignment's questions)

### 1. LLM JSON reliability
- The prompt pins **exactly one** top-level key (`sub_queries`), forbids extra
  fields, and includes a concrete topic-agnostic example.
- I request Azure's `response_format={"type": "json_object"}` to bias toward valid JSON.
- Parsing is layered & defensive: strip ```` ```json ```` fences → extract the first
  balanced `{...}` object even amid prose → `json.loads` → **schema-validate each item**,
  dropping hallucinated types/empty queries rather than crashing.
- On failure I **retry up to 3 times with exponential backoff** (1s, 2s, 4s, capped).
  After exhausting retries the API returns `503 llm_unavailable` with the failure detail.

### 2. Embedding model choice — `all-MiniLM-L6-v2`
I chose MiniLM over `all-mpnet-base-v2` deliberately. MiniLM is ~5× faster and
~2× smaller (384-dim vs 768-dim) with only a modest quality drop on short-text
semantic similarity. A single fan-out embeds 12-15 queries against many content
chunks on CPU, so latency dominates UX here. For a production system where recall
on nuanced phrasing matters more than latency — or where a GPU is available — I'd
benchmark mpnet (or a domain-tuned model) and likely use it for offline/batch scoring
while keeping MiniLM for interactive requests. The model name is configurable via `.env`.

### 3. Similarity threshold — kept at 0.72, but treated as tunable
0.72 is a reasonable starting cutoff for "covered vs gap" with MiniLM cosine scores.
In quick local checks, clearly on-topic queries landed ~0.78-0.85 and off-topic ones
~0.05-0.40, with genuinely borderline phrasing in the 0.6-0.72 band — which is exactly
where a threshold should sit. **How I'd tune it:** assemble a small labelled set of
(sub-query, content, is_covered) pairs, sweep the threshold, and pick the value that
maximises F1 (or favour recall if missing a gap is costlier than a false "covered").
The threshold is per-deployment configurable (`SIMILARITY_THRESHOLD`) and likely needs
to differ per embedding model.

### 4. Content parsing robustness
- **No clear first paragraph:** falls back to the first non-empty text block; if none,
  the Direct Answer check scores 0 with an actionable recommendation instead of erroring.
- **Boilerplate:** `nav/header/footer/script/style/aside/form` are stripped before
  readability scoring so menus/cookie banners don't pollute the grade level.
- **JS-heavy / empty HTML:** `httpx` fetches static HTML only; if the body is empty we
  return `422 empty_content`. (A headless-browser fallback is noted as future work.)
- **Login walls / unreachable URLs:** non-2xx, timeouts, and bad hosts all surface as
  `422 url_fetch_failed` with a human-readable `detail`.

### 5. Failure modes
- LLM timeout/auth/network → caught, retried, then `503` (never a bare 500).
- Malformed JSON → retried, then `503`.
- URL fetch issues → `422` with detail.
- Missing Azure config → `503 llm_unavailable` up front.
- Empty/too-short content → graceful 0-scores with recommendations.

---

## 🧪 Tests

24 tests, all passing:

- **Feature 1** — one passing + one (or more) failing case **per check**, plus
  boundary tests for every scoring tier (word-count bands, FK grade ladder, h-tag
  violation counts).
- **Feature 2** — the LLM is **mocked** to validate the parts we own: clean JSON,
  fenced JSON, JSON-in-prose, dropping hallucinated types/extra fields, invalid JSON
  raising, retry-then-succeed, retry-exhaustion → `LLMUnavailableError`, and that the
  prompt actually contains all 6 types + JSON rules.

```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

---

## ⏭️ What I'd improve with more time
- Move CPU-bound spaCy/embedding work to a thread/process pool for concurrency under load.
- Add a Playwright/headless-browser fallback for JS-rendered pages.
- Cache embeddings of repeated content and a fixed LLM fixture for offline/CI runs.
- Tune the similarity threshold on a small labelled dataset (per embedding model).
- Add `en_core_web_lg` and benchmark dependency-parse accuracy on the declarative check.
- Stronger guarantee on "≥2 per type": currently we validate types and rely on the
  prompt; I'd add a post-generation top-up call if a type is under-represented.

---

## 📋 API quick reference

**Feature 1**
```jsonc
POST /api/aeo/analyze
{ "input_type": "text", "input_value": "<h1>...</h1><p>...</p>" }   // or "url"
```

**Feature 2**
```jsonc
POST /api/fanout/generate
{ "target_query": "best AI writing tool for SEO",
  "existing_content": "optional article text — enables gap analysis" }
```
`covered`, `similarity_score`, and `gap_summary` are only present when
`existing_content` is supplied.
