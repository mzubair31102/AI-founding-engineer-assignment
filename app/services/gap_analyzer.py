from __future__ import annotations

import functools
import re
from typing import List, Tuple

DEFAULT_MODEL = "all-MiniLM-L6-v2"
DEFAULT_THRESHOLD = 0.72


@functools.lru_cache(maxsize=2)
def _get_model(model_name: str = DEFAULT_MODEL):


    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(model_name)


def chunk_content(content: str) -> List[str]:
    content = (content or "").strip()
    if not content:
        return []

    raw_chunks = re.split(r"(?<=[.!?])\s+|\n+", content)
    chunks = [re.sub(r"\s+", " ", c).strip() for c in raw_chunks]
    return [c for c in chunks if len(c.split()) >= 3]


def _cosine_matrix(query_vecs, chunk_vecs):
    import numpy as np

    return np.matmul(query_vecs, chunk_vecs.T)


def analyze_gaps(
    sub_queries: List[str],
    content: str,
    threshold: float = DEFAULT_THRESHOLD,
    model_name: str = DEFAULT_MODEL,
) -> List[Tuple[bool, float]]:
    chunks = chunk_content(content)
    if not chunks or not sub_queries:
        return [(False, 0.0) for _ in sub_queries]

    model = _get_model(model_name)
    chunk_vecs = model.encode(chunks, normalize_embeddings=True, convert_to_numpy=True)
    query_vecs = model.encode(sub_queries, normalize_embeddings=True, convert_to_numpy=True)

    sims = _cosine_matrix(query_vecs, chunk_vecs)

    results: List[Tuple[bool, float]] = []
    for row in sims:
        max_sim = float(row.max())
        results.append((max_sim >= threshold, round(max_sim, 4)))
    return results
