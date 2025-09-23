from __future__ import annotations

import logging
from typing import Dict, List, Optional

from app.core.config import settings
from app.services.openai_service import OpenAIService

from .prompts import build_prompt
from .retriever import RagRetriever


logger = logging.getLogger(__name__)


class RagChain:
    def __init__(self, retriever: Optional[RagRetriever] = None):
        self.retriever = retriever or RagRetriever()
        self.openai_service: OpenAIService = self.retriever.openai_service

    async def run(
        self,
        question: str,
        filters: Optional[Dict[str, str]] = None,
        top_k: Optional[int] = None,
        score_threshold: Optional[float] = None,
    ) -> Dict[str, object]:
        primary_top_k = top_k or settings.rag_top_k
        primary_threshold = score_threshold if score_threshold is not None else settings.rag_score_threshold

        contexts = await self.retriever.retrieve(
            query=question,
            filters=filters,
            top_k=primary_top_k,
            score_threshold=primary_threshold,
        )

        if not contexts:
            fallback_threshold = -0.05 if primary_threshold >= 0 else primary_threshold
            fallback_top_k = max(primary_top_k * 2, settings.rag_top_k)
            logger.debug(
                "No contexts found for query '%s'. Retrying with top_k=%s threshold=%s",
                question,
                fallback_top_k,
                fallback_threshold,
            )
            contexts = await self.retriever.retrieve(
                query=question,
                filters=filters,
                top_k=fallback_top_k,
                score_threshold=fallback_threshold,
            )

        if not contexts:
            return {
                'answer': "I could not find supporting material for that request.",
                'sources': [],
                'usage': None,
            }

        prompt = build_prompt(question, contexts)
        messages = [
            {
                'role': 'system',
                'content': 'You are a precise German language tutor. Base your answer only on the provided context.'
            },
            {
                'role': 'user',
                'content': prompt
            },
        ]

        response = await self.openai_service.chat_completion(
            messages=messages,
            max_tokens=600,
            temperature=0.2
        )

        content = (
            response.get('content')
            or response.get('choices', [{}])[0].get('message', {}).get('content')
            or ''
        ).strip()

        sources = [
            {
                'chunk_id': ctx.get('chunk_id'),
                'source': ctx.get('metadata', {}).get('source_name') or ctx.get('metadata', {}).get('source_path'),
                'score': ctx.get('score'),
                'metadata': ctx.get('metadata'),
            }
            for ctx in contexts
        ]

        return {
            'answer': content,
            'sources': sources,
            'usage': response.get('usage'),
        }


__all__ = ['RagChain']
