from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.api import aeo, fanout
from app.config import get_settings

app = FastAPI(title="AEGIS — AI Engineer Assignment")


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(aeo.router, prefix="/api/aeo", tags=["aeo"])
app.include_router(fanout.router, prefix="/api/fanout", tags=["fanout"])


@app.get("/api/health")
async def health():
    settings = get_settings()
    return {
        "status": "ok",
        "llm_configured": settings.azure_configured,
        "model": settings.model_label,
        "embedding_model": settings.embedding_model,
        "similarity_threshold": settings.similarity_threshold,
    }


_FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"


@app.get("/")
async def root():
    index = _FRONTEND_DIR / "index.html"
    if index.exists():
        return FileResponse(index)
    return {"message": "Welcome to the AEGIS AI Engineer Assignment API"}


if _FRONTEND_DIR.exists():
    app.mount("/app", StaticFiles(directory=str(_FRONTEND_DIR), html=True), name="frontend")
