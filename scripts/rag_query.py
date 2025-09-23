"""Minimal CLI to query the existing RAG vector store."""
from __future__ import annotations

import argparse
import asyncio
import json
from typing import Any, Dict, Optional

from app.services.rag.chains import RagChain
from app.services.rag.retriever import RagRetriever


async def _query(question: str, filters: Optional[Dict[str, Any]], top_k: Optional[int], threshold: Optional[float]) -> None:
    retriever = RagRetriever()
    chain = RagChain(retriever=retriever)

    result = await chain.run(
        question=question,
        filters=filters,
        top_k=top_k,
        score_threshold=threshold,
    )

    print("Answer:\n", result.get("answer", ""))
    print("\nSources:")
    for src in result.get("sources", []):
        meta = src.get("metadata", {})
        print(
            f" - {src.get('source')} | score={src.get('score'):.3f} | chunk={src.get('chunk_id')} | page={meta.get('page')}"
        )

    if usage := result.get("usage"):
        print("\nUsage:", usage)


def main() -> None:
    parser = argparse.ArgumentParser(description="Query the RAG vector store")
    parser.add_argument("question", help="Question to ask the knowledge base")
    parser.add_argument(
        "--filters",
        help="Optional JSON string of metadata filters",
    )
    parser.add_argument("--top-k", type=int, help="Override top_k retrieval count")
    parser.add_argument(
        "--score-threshold",
        type=float,
        help="Override minimum similarity score",
    )
    args = parser.parse_args()

    filters = json.loads(args.filters) if args.filters else None
    asyncio.run(_query(args.question, filters, args.top_k, args.score_threshold))


if __name__ == "__main__":
    main()
