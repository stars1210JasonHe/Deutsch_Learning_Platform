from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Optional

import app.core.config as app_config
from app.services.openai_service import OpenAIService

from .vector_store import LocalVectorStore


class RagRetriever:
    def __init__(self, vector_path: Optional[str] = None):
        self.vector_path = Path(vector_path or app_config.settings.rag_vector_path)
        self.store = LocalVectorStore(self.vector_path)
        self.openai_service = OpenAIService()

    async def retrieve(
        self,
        query: str,
        top_k: Optional[int] = None,
        score_threshold: Optional[float] = None,
        filters: Optional[Dict[str, str]] = None,
    ) -> List[Dict]:
        if not app_config.settings.rag_enabled:
            raise RuntimeError("RAG is disabled via configuration")
        if not query.strip():
            return []

        embedding = await self.openai_service.embed_texts([query], model=app_config.settings.rag_embed_model)
        if not embedding:
            return []

        threshold = score_threshold if score_threshold is not None else app_config.settings.rag_score_threshold
        limit = top_k or app_config.settings.rag_top_k
        results = self.store.similarity_search(embedding[0], top_k=limit, score_threshold=threshold)

        formatted: List[Dict] = []
        for metadata, score in results:
            if filters and any(str(metadata.get(k)) != str(v) for k, v in filters.items()):
                continue
            content = metadata.get('content', '')
            formatted.append({
                'chunk_id': metadata.get('chunk_id'),
                'score': score,
                'content': content,
                'metadata': {k: v for k, v in metadata.items() if k != 'content'},
            })
        return formatted

    def status(self) -> Dict[str, object]:
        manifest = self.store.load_manifest()
        return {
            'vector_path': str(self.vector_path),
            'document_count': len(manifest),
            'chunk_count': self.store.count,
            'manifest': manifest,
        }


__all__ = ['RagRetriever']
