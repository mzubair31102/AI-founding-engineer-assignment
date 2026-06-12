from __future__ import annotations

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from app.config import get_settings
from app.models.schemas import FanoutRequest, FanoutResponse
from app.services.fanout_engine import LLMUnavailableError, run_fanout

router = APIRouter()


@router.post(
    "/generate",
    response_model=FanoutResponse,
    response_model_exclude_none=True,
    responses={503: {"description": "LLM unavailable / invalid response"}},
)
async def generate(request: FanoutRequest):
    settings = get_settings()
    if not settings.azure_configured:
        return JSONResponse(
            status_code=503,
            content={
                "error": "llm_unavailable",
                "message": "Fan-out generation failed. The LLM is not configured.",
                "detail": "Set AZURE_OPENAI_* environment variables in your .env file.",
            },
        )

    try:
        result = run_fanout(
            target_query=request.target_query,
            existing_content=request.existing_content,
        )
    except LLMUnavailableError as exc:
        return JSONResponse(
            status_code=503,
            content={
                "error": "llm_unavailable",
                "message": exc.message,
                "detail": exc.detail,
            },
        )
    return result
