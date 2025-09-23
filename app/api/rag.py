from __future__ import annotations

import logging
from pathlib import Path
from typing import List

from fastapi import APIRouter, HTTPException

import app.core.config as app_config
from app.schemas.rag import (
    RagAnswer,
    RagQuery,
    RagRefreshRequest,
    RagStatus,
)
from app.services.rag.chains import RagChain
from app.services.rag.ingest import collect_source_files, ingest_sources
from app.services.rag.retriever import RagRetriever

router = APIRouter(prefix="/rag", tags=["Retrieval"])

logger = logging.getLogger(__name__)

DEFAULT_SOURCE_DIRS = [Path("resources"), Path("docs")]


def _ensure_enabled() -> None:
    if not app_config.settings.rag_enabled:
        raise HTTPException(status_code=503, detail="RAG features are disabled")


@router.post("/query", response_model=RagAnswer)
async def query_rag(request: RagQuery) -> RagAnswer:
    _ensure_enabled()
    chain = RagChain()
    try:
        result = await chain.run(
            question=request.question,
            filters=request.filters,
            top_k=request.top_k,
            score_threshold=request.score_threshold,
        )
    except Exception as exc:  # pragma: no cover - defensive guard
        logger.exception("RAG query failed")
        raise HTTPException(status_code=500, detail="RAG query failed") from exc
    return RagAnswer(**result)


@router.get("/status", response_model=RagStatus)
async def rag_status() -> RagStatus:
    _ensure_enabled()
    retriever = RagRetriever()
    status = retriever.status()
    return RagStatus(**status)


@router.post("/refresh")
async def rag_refresh(request: RagRefreshRequest) -> dict:
    _ensure_enabled()
    if not app_config.settings.rag_refresh_token:
        raise HTTPException(status_code=400, detail="RAG refresh token is not configured")
    if request.token != app_config.settings.rag_refresh_token:
        raise HTTPException(status_code=403, detail="Invalid refresh token")

    raw_paths: List[Path] = []
    if request.paths:
        raw_paths = [Path(p) for p in request.paths]
    else:
        for candidate in DEFAULT_SOURCE_DIRS:
            if candidate.exists():
                raw_paths.append(candidate)

    if not raw_paths:
        raise HTTPException(status_code=400, detail="No valid source paths supplied")

    files = collect_source_files(raw_paths)
    if not files:
        raise HTTPException(status_code=400, detail="No ingestible files discovered")

    summary = await ingest_sources(
        files,
        vector_path=Path(request.vector_path) if request.vector_path else None,
    )
    return {"status": "ok", "summary": summary}


__all__ = ["router"]




