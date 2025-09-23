"""CLI helper to ingest specific files into the local RAG vector store."""
from __future__ import annotations

import argparse
import asyncio
from pathlib import Path
from typing import Iterable

from app.services.rag.ingest import collect_source_files, ingest_sources


async def _ingest(paths: Iterable[str], vector_path: str | None) -> None:
    source_paths = [Path(p) for p in paths]
    files = collect_source_files(source_paths)
    if not files:
        print("No ingestible files found.")
        return

    target = Path(vector_path) if vector_path else None
    summary = await ingest_sources(files, vector_path=target)
    print(summary)


def main() -> None:
    parser = argparse.ArgumentParser(description="Ingest files into the RAG store")
    parser.add_argument("paths", nargs="+", help="Files or directories to ingest")
    parser.add_argument(
        "--vector-path",
        dest="vector_path",
        help="Override the RAG vector store path (defaults to settings.rag_vector_path)",
    )
    args = parser.parse_args()

    asyncio.run(_ingest(args.paths, args.vector_path))


if __name__ == "__main__":
    main()
