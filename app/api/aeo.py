from __future__ import annotations

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from app.models.schemas import AEOAnalyzeRequest, AEOAnalyzeResponse, InputType
from app.services.aeo_checks import run_pipeline
from app.services.content_parser import URLFetchError, fetch_url, parse_content

router = APIRouter()


@router.post(
    "/analyze",
    response_model=AEOAnalyzeResponse,
    responses={422: {"description": "URL fetch failed / unprocessable content"}},
)
async def analyze(request: AEOAnalyzeRequest):

    if request.input_type == InputType.url:
        try:
            raw = await fetch_url(request.input_value)
        except URLFetchError as exc:
            return JSONResponse(
                status_code=422,
                content={
                    "error": "url_fetch_failed",
                    "message": exc.message,
                    "detail": exc.detail,
                },
            )
        parsed = parse_content(raw, force_html=True)
    else:
        parsed = parse_content(request.input_value)

    if not parsed.clean_text.strip():
        return JSONResponse(
            status_code=422,
            content={
                "error": "empty_content",
                "message": "No readable content could be extracted.",
                "detail": "The page or text contained no analysable body content.",
            },
        )

    return run_pipeline(parsed)
