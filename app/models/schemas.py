from __future__ import annotations

from enum import Enum
from typing import List, Optional

from pydantic import BaseModel, Field


class InputType(str, Enum):
    url = "url"
    text = "text"


class ErrorResponse(BaseModel):
    error: str
    message: str
    detail: Optional[str] = None


class AEOAnalyzeRequest(BaseModel):
    input_type: InputType = Field(..., description="Either 'url' or 'text'.")
    input_value: str = Field(..., min_length=1, description="A URL or raw HTML/plain text.")


class CheckResult(BaseModel):

    check_id: str
    name: str
    passed: bool
    score: int
    max_score: int
    details: dict
    recommendation: Optional[str] = None


class AEOAnalyzeResponse(BaseModel):
    aeo_score: int = Field(..., description="Normalised AEO Readiness Score (0-100).")
    band: str
    checks: List[CheckResult]


class SubQueryType(str, Enum):
    comparative = "comparative"
    feature_specific = "feature_specific"
    use_case = "use_case"
    trust_signals = "trust_signals"
    how_to = "how_to"
    definitional = "definitional"


class FanoutRequest(BaseModel):
    target_query: str = Field(..., min_length=1)
    existing_content: Optional[str] = Field(
        default=None,
        description="Optional article text. When provided, gap analysis runs.",
    )


class SubQuery(BaseModel):
    type: SubQueryType
    query: str

    covered: Optional[bool] = None
    similarity_score: Optional[float] = None


class GapSummary(BaseModel):
    covered: int
    total: int
    coverage_percent: int
    covered_types: List[str]
    missing_types: List[str]


class FanoutResponse(BaseModel):
    target_query: str
    model_used: str
    total_sub_queries: int
    sub_queries: List[SubQuery]

    gap_summary: Optional[GapSummary] = None
