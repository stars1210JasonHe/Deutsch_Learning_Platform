"""Utility to run RAG queries and flag fallback answers."""
from __future__ import annotations

import argparse
import asyncio
import json
from typing import Any, Dict, Optional

from app.services.rag.chains import RagChain
from app.services.rag.retriever import RagRetriever

FALLBACK_PHRASES = {
    "i could not find supporting material for that request.",
    "i do not have enough information to answer that question.",
    "no supporting material found.",
}


async def _query(
    question: str,
    filters: Optional[Dict[str, Any]],
    top_k: Optional[int],
    score_threshold: Optional[float],
) -> Dict[str, Any]:
    retriever = RagRetriever()
    chain = RagChain(retriever=retriever)
    return await chain.run(
        question=question,
        filters=filters,
        top_k=top_k,
        score_threshold=score_threshold,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Inspect RAG answer quality")
    parser.add_argument("question", help="Question to ask the RAG chain")
    parser.add_argument(
        "--filters",
        help="Optional JSON string containing metadata filters",
    )
    parser.add_argument("--top-k", type=int, help="Override retrieval top_k")
    parser.add_argument(
        "--score-threshold",
        type=float,
        help="Override score threshold",
    )

    args = parser.parse_args()

    filters: Optional[Dict[str, Any]] = None
    if args.filters:
        try:
            filters = json.loads(args.filters)
        except json.JSONDecodeError as exc:
            parser.error(f"Invalid JSON for filters: {exc}")

    result = asyncio.run(
        _query(
            question=args.question,
            filters=filters,
            top_k=args.top_k,
            score_threshold=args.score_threshold,
        )
    )

    answer = (result.get("answer") or "").strip()
    sources = result.get("sources", [])
    usage = result.get("usage")

    fallback = answer.lower() in FALLBACK_PHRASES

    print("Question:", args.question)
    print("Answer:\n", answer or "<empty>")
    print("\nSources ({}):".format(len(sources)))
    for source in sources:
        meta = source.get("metadata", {})
        label = meta.get("source_name") or source.get("source") or "?"
        page = meta.get("page")
        score = source.get("score")
        print(f" - {label} (page {page}, score={score})")

    if usage:
        print("\nUsage:", usage)

    print("\nFallback detected:" if fallback else "\nFallback detected: False", fallback)


if __name__ == "__main__":
    main()
