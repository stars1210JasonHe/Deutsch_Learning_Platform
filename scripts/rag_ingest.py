"""CLI utilities for ingestion of Retrieval-Augmented Generation corpora."""
from __future__ import annotations

import argparse
import json
import asyncio
from pathlib import Path
from typing import List

from app.services.rag.ingest import collect_source_files, ingest_sources


def _default_paths() -> List[Path]:
    defaults = [Path('resources'), Path('docs')]
    return [p for p in defaults if p.exists()]


def command_scan(args: argparse.Namespace) -> int:
    paths = [Path(p) for p in (args.paths or [])] or _default_paths()
    files = collect_source_files(paths)
    for file_path in files:
        print(file_path)
    print(f"Total files discovered: {len(files)}")
    return 0


def command_ingest(args: argparse.Namespace) -> int:
    paths = [Path(p) for p in (args.paths or [])] or _default_paths()
    files = collect_source_files(paths)
    if not files:
        print("No ingestible files found.")
        return 1

    summary = asyncio.run(
        ingest_sources(files, Path(args.vector_path) if args.vector_path else None)
    )
    print(json.dumps(summary, indent=2))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="RAG ingestion tools")
    parser.add_argument('--vector-path', help='Override vector store path')
    subparsers = parser.add_subparsers(dest='command', required=True)

    scan = subparsers.add_parser('scan', help='List files that would be ingested')
    scan.add_argument('paths', nargs='*', help='Optional paths to scan')
    scan.set_defaults(func=command_scan)

    ingest = subparsers.add_parser('ingest', help='Ingest the supplied paths')
    ingest.add_argument('paths', nargs='*', help='Optional paths to ingest')
    ingest.set_defaults(func=command_ingest)

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    return args.func(args)


if __name__ == '__main__':
    raise SystemExit(main())

