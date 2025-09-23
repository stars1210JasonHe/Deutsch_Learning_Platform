from __future__ import annotations

import asyncio
import csv
import hashlib
import logging
from dataclasses import dataclass
from datetime import datetime, UTC
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence

from pypdf import PdfReader

try:
    from docx import Document  # type: ignore
except ImportError:  # pragma: no cover - optional dependency
    Document = None  # type: ignore

from openpyxl import load_workbook

import app.core.config as app_config
from app.services.openai_service import OpenAIService

from .vector_store import LocalVectorStore

logger = logging.getLogger(__name__)

SUPPORTED_EXTENSIONS = {
    '.pdf', '.md', '.markdown', '.txt', '.docx', '.xlsx', '.csv'
}

CHUNK_SIZE_WORDS = 800
CHUNK_OVERLAP_WORDS = 120


def _utc_now_iso() -> str:
    """Return an ISO-8601 UTC timestamp with trailing Z."""
    return datetime.now(UTC).isoformat().replace('+00:00', 'Z')


@dataclass
class DocumentChunk:
    chunk_id: str
    text: str
    metadata: Dict[str, object]


def compute_checksum(path: Path) -> str:
    hasher = hashlib.sha256()
    with path.open('rb') as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b''):
            hasher.update(block)
    return hasher.hexdigest()


def split_text_to_chunks(text: str, chunk_size: int = CHUNK_SIZE_WORDS, overlap: int = CHUNK_OVERLAP_WORDS) -> List[str]:
    words = text.split()
    if not words:
        return []

    chunks: List[str] = []
    start = 0
    total = len(words)
    while start < total:
        end = min(total, start + chunk_size)
        chunk_words = words[start:end]
        chunks.append(' '.join(chunk_words).strip())
        if end == total:
            break
        start = max(end - overlap, 0)
    return [c for c in chunks if c]


def extract_markdown_chunks(path: Path, source_id: str) -> List[DocumentChunk]:
    text = path.read_text(encoding='utf-8', errors='ignore')
    sections: List[str] = []
    buffer: List[str] = []
    for line in text.splitlines():
        if line.strip().startswith('#') and buffer:
            sections.append('\n'.join(buffer).strip())
            buffer = [line]
        else:
            buffer.append(line)
    if buffer:
        sections.append('\n'.join(buffer).strip())

    chunks: List[DocumentChunk] = []
    for idx, section in enumerate(sections):
        for sub_idx, chunk in enumerate(split_text_to_chunks(section)):
            chunk_id = f"{source_id}::md::{idx}-{sub_idx}"
            chunks.append(DocumentChunk(
                chunk_id=chunk_id,
                text=chunk,
                metadata={
                    'source_type': 'markdown',
                    'section_index': idx,
                    'section_part': sub_idx,
                }
            ))
    return chunks


def extract_pdf_chunks(path: Path, source_id: str) -> List[DocumentChunk]:
    reader = PdfReader(str(path))
    chunks: List[DocumentChunk] = []
    for page_index, page in enumerate(reader.pages):
        try:
            text = page.extract_text() or ''
        except Exception:  # pragma: no cover - fallback when PyPDF fails
            logger.exception("Failed to extract text from %s page %s", path, page_index + 1)
            text = ''
        for segment_index, chunk in enumerate(split_text_to_chunks(text)):
            chunk_id = f"{source_id}::pdf::{page_index + 1}-{segment_index}"
            chunks.append(DocumentChunk(
                chunk_id=chunk_id,
                text=chunk,
                metadata={
                    'source_type': 'pdf',
                    'page': page_index + 1,
                    'page_part': segment_index,
                }
            ))
    return chunks


async def extract_pdf_chunks_with_vision(path: Path, source_id: str, openai_service=None, max_pages: int = None) -> List[DocumentChunk]:
    """
    Extract PDF chunks using vision-based OCR for image-based PDFs.

    Args:
        path: Path to PDF file
        source_id: Unique source identifier
        openai_service: OpenAI service instance for vision
        max_pages: Maximum pages to process (None for all pages)

    Returns:
        List of document chunks with extracted text
    """
    try:
        import fitz  # PyMuPDF for image conversion
    except ImportError:
        logger.warning("PyMuPDF not available - falling back to regular PDF extraction")
        return extract_pdf_chunks(path, source_id)

    if not openai_service:
        from app.services.openai_service import OpenAIService
        openai_service = OpenAIService()

    if not openai_service.client:
        logger.warning("OpenAI client not available - falling back to regular PDF extraction")
        return extract_pdf_chunks(path, source_id)

    chunks: List[DocumentChunk] = []

    try:
        # First try regular text extraction
        regular_chunks = extract_pdf_chunks(path, source_id)

        # Check if we got meaningful text
        total_text = ''.join(chunk.text for chunk in regular_chunks)
        if len(total_text.strip()) > 100:  # If we got substantial text, use it
            logger.info(f"Regular PDF extraction successful for {path.name} - {len(regular_chunks)} chunks")
            return regular_chunks

        logger.info(f"Regular PDF extraction yielded minimal text for {path.name} - trying vision extraction")

        # Open PDF for image conversion
        pdf_doc = fitz.open(str(path))
        total_pages = len(pdf_doc)

        if max_pages:
            total_pages = min(total_pages, max_pages)
            logger.info(f"Processing {total_pages} pages (limited from {len(pdf_doc)} total)")

        for page_num in range(total_pages):
            page = pdf_doc[page_num]

            # Convert page to image
            mat = fitz.Matrix(2.0, 2.0)  # 2x scaling for better quality
            pix = page.get_pixmap(matrix=mat)
            img_data = pix.tobytes("png")

            logger.info(f"Processing page {page_num + 1}/{total_pages} with vision...")

            try:
                # Extract text using OpenAI Vision
                extracted_text = await openai_service.analyze_pdf_page_image(img_data, page_num + 1)

                if extracted_text.strip():
                    # Split into chunks
                    for chunk_index, chunk_text in enumerate(split_text_to_chunks(extracted_text)):
                        chunk_id = f"{source_id}::pdf-vision::{page_num + 1}-{chunk_index}"
                        chunks.append(DocumentChunk(
                            chunk_id=chunk_id,
                            text=chunk_text,
                            metadata={
                                'source_type': 'pdf-vision',
                                'page': page_num + 1,
                                'page_part': chunk_index,
                                'extraction_method': 'openai-vision'
                            }
                        ))

                    logger.info(f"Extracted {len(extracted_text)} characters from page {page_num + 1}")
                else:
                    logger.warning(f"No text extracted from page {page_num + 1}")

            except Exception as e:
                logger.error(f"Vision extraction failed for page {page_num + 1}: {e}")
                continue

        pdf_doc.close()

        logger.info(f"Vision extraction completed: {len(chunks)} chunks from {total_pages} pages")
        return chunks

    except Exception as e:
        logger.error(f"Error in vision-enhanced PDF extraction for {path}: {e}")
        # Fallback to regular extraction
        return extract_pdf_chunks(path, source_id)


def extract_docx_chunks(path: Path, source_id: str) -> List[DocumentChunk]:
    if Document is None:
        raise RuntimeError("python-docx is required to process DOCX files but is not installed")
    document = Document(str(path))
    paragraphs = [p.text.strip() for p in document.paragraphs if p.text and p.text.strip()]
    text = '\n'.join(paragraphs)
    chunks: List[DocumentChunk] = []
    for idx, chunk in enumerate(split_text_to_chunks(text)):
        chunk_id = f"{source_id}::docx::{idx}"
        chunks.append(DocumentChunk(
            chunk_id=chunk_id,
            text=chunk,
            metadata={
                'source_type': 'docx',
                'paragraph_block': idx,
            }
        ))
    return chunks


def extract_spreadsheet_chunks(path: Path, source_id: str) -> List[DocumentChunk]:
    workbook = load_workbook(filename=str(path), read_only=True, data_only=True)
    chunks: List[DocumentChunk] = []
    chunk_index = 0
    for sheet in workbook.sheetnames:
        sheet_obj = workbook[sheet]
        statements: List[str] = []
        for row in sheet_obj.iter_rows(values_only=True):
            cells = [str(cell) for cell in row if cell not in (None, '')]
            if cells:
                statements.append(' | '.join(cells))
                if len(statements) >= 25:
                    text = '\n'.join(statements)
                    chunk_id = f"{source_id}::sheet::{sheet}-{chunk_index}"
                    chunks.append(DocumentChunk(
                        chunk_id=chunk_id,
                        text=text,
                        metadata={'source_type': 'spreadsheet', 'sheet': sheet, 'row_block': chunk_index}
                    ))
                    statements = []
                    chunk_index += 1
        if statements:
            text = '\n'.join(statements)
            chunk_id = f"{source_id}::sheet::{sheet}-{chunk_index}"
            chunks.append(DocumentChunk(
                chunk_id=chunk_id,
                text=text,
                metadata={'source_type': 'spreadsheet', 'sheet': sheet, 'row_block': chunk_index}
            ))
            chunk_index += 1
    workbook.close()
    return chunks


def extract_csv_chunks(path: Path, source_id: str) -> List[DocumentChunk]:
    chunks: List[DocumentChunk] = []
    with path.open('r', encoding='utf-8', errors='ignore') as handle:
        reader = csv.reader(handle)
        buffer: List[str] = []
        block = 0
        for row in reader:
            cells = [cell.strip() for cell in row if cell.strip()]
            if not cells:
                continue
            buffer.append(' | '.join(cells))
            if len(buffer) >= 25:
                text_segment = '\n'.join(buffer)
                chunk_id = f"{source_id}::csv::{block}"
                chunks.append(DocumentChunk(
                    chunk_id=chunk_id,
                    text=text_segment,
                    metadata={'source_type': 'spreadsheet', 'row_block': block}
                ))
                buffer = []
                block += 1
        if buffer:
            text_segment = '\n'.join(buffer)
            chunk_id = f"{source_id}::csv::{block}"
            chunks.append(DocumentChunk(
                chunk_id=chunk_id,
                text=text_segment,
                metadata={'source_type': 'spreadsheet', 'row_block': block}
            ))
    return chunks


def extract_text_chunks(path: Path, source_id: str) -> List[DocumentChunk]:
    text = path.read_text(encoding='utf-8', errors='ignore')
    chunks: List[DocumentChunk] = []
    for idx, chunk in enumerate(split_text_to_chunks(text)):
        chunk_id = f"{source_id}::text::{idx}"
        chunks.append(DocumentChunk(
            chunk_id=chunk_id,
            text=chunk,
            metadata={
                'source_type': 'text',
                'chunk_index': idx,
            }
        ))
    return chunks


EXTRACTORS = {
    '.md': extract_markdown_chunks,
    '.markdown': extract_markdown_chunks,
    '.pdf': extract_pdf_chunks,
    '.docx': extract_docx_chunks,
    '.txt': extract_text_chunks,
    '.xlsx': extract_spreadsheet_chunks,
    '.csv': extract_csv_chunks,
}


def _normalise_source_id(path: Path, workspace_root: Path) -> str:
    try:
        rel = path.resolve().relative_to(workspace_root)
        return rel.as_posix()
    except ValueError:
        return path.resolve().as_posix()


def collect_source_files(inputs: Iterable[Path]) -> List[Path]:
    files: List[Path] = []
    for item in inputs:
        if item.is_file() and item.suffix.lower() in SUPPORTED_EXTENSIONS:
            files.append(item)
        elif item.is_dir():
            for path in item.rglob('*'):
                if path.is_file() and path.suffix.lower() in SUPPORTED_EXTENSIONS:
                    files.append(path)
    unique = {p.resolve() for p in files}
    return sorted(unique, key=lambda p: p.as_posix())


def _group_existing_embeddings(store: LocalVectorStore) -> Dict[str, List[int]]:
    grouped: Dict[str, List[int]] = {}
    if store.count == 0:
        return grouped
    embeddings, metadata = store.dump()
    for idx, meta in enumerate(metadata):
        source_path = meta.get('source_path')
        if not source_path:
            continue
        grouped.setdefault(source_path, []).append(idx)
    return grouped


async def embed_chunks(openai_service: OpenAIService, chunks: List[DocumentChunk]) -> List[List[float]]:
    texts = [chunk.text for chunk in chunks]
    return await openai_service.embed_texts(texts, model=app_config.settings.rag_embed_model)


async def ingest_sources_with_vision(
    sources: Sequence[Path],
    vector_path: Optional[Path] = None,
    workspace_root: Optional[Path] = None,
    use_vision_for_pdfs: bool = True,
    max_pdf_pages: Optional[int] = None,
) -> Dict[str, object]:
    """
    Enhanced ingest function that uses OpenAI Vision for image-based PDFs.

    Args:
        sources: Sequence of file paths to ingest
        vector_path: Path to vector store
        workspace_root: Root directory for relative paths
        use_vision_for_pdfs: Whether to use vision extraction for PDFs
        max_pdf_pages: Maximum pages to process per PDF (None for all)

    Returns:
        Ingestion summary dictionary
    """
    sources = [s if isinstance(s, Path) else Path(s) for s in sources]
    if not app_config.settings.rag_enabled:
        logger.warning("RAG ingestion requested but RAG is disabled via configuration")
        return {
            'indexed_files': 0,
            'reused_files': 0,
            'chunks_indexed': 0,
            'chunks_reused': 0,
            'skipped_files': len(sources),
            'vision_processed_pdfs': 0,
            'total_chunks': 0,
            'total_files': len(sources),
            'status': 'rag_disabled',
        }
    workspace_root = workspace_root or Path.cwd()
    vector_path = vector_path or Path(app_config.settings.rag_vector_path)

    store = LocalVectorStore(vector_path)
    manifest = store.load_manifest()
    existing_groups = _group_existing_embeddings(store)
    embeddings_matrix, existing_metadata = store.dump()

    openai_service = OpenAIService()
    ingest_summary = {
        'indexed_files': 0,
        'reused_files': 0,
        'chunks_indexed': 0,
        'chunks_reused': 0,
        'skipped_files': 0,
        'vision_processed_pdfs': 0,
    }

    new_embeddings: List[List[float]] = []
    new_metadata: List[Dict] = []
    new_manifest: Dict[str, Dict] = {}

    existing_vectors = embeddings_matrix

    for source in sources:
        source_path = source.resolve()
        source_id = _normalise_source_id(source_path, workspace_root)
        checksum = compute_checksum(source_path)
        manifest_entry = manifest.get(source_id)
        unchanged = manifest_entry and manifest_entry.get('checksum') == checksum

        if unchanged and source_id in existing_groups:
            # Reuse existing vectors
            for idx in existing_groups[source_id]:
                embedding = existing_vectors[idx].tolist()
                metadata = existing_metadata[idx]
                new_embeddings.append(embedding)
                new_metadata.append(metadata)
            ingest_summary['reused_files'] += 1
            ingest_summary['chunks_reused'] += len(existing_groups[source_id])
            new_manifest[source_id] = {
                'checksum': checksum,
                'chunk_count': len(existing_groups[source_id]),
                'updated_at': _utc_now_iso(),
            }
            continue

        # Choose extractor - use vision for PDFs if enabled
        if source_path.suffix.lower() == '.pdf' and use_vision_for_pdfs:
            logger.info(f"Using vision extraction for PDF: {source_path.name}")
            try:
                chunks = await extract_pdf_chunks_with_vision(
                    source_path,
                    source_id,
                    openai_service,
                    max_pages=max_pdf_pages
                )
                ingest_summary['vision_processed_pdfs'] += 1
            except Exception as e:
                logger.error(f"Vision extraction failed for {source_path}, falling back to regular: {e}")
                extractor = EXTRACTORS.get(source_path.suffix.lower())
                if extractor:
                    chunks = extractor(source_path, source_id)
                else:
                    chunks = []
        else:
            # Use regular extractors
            extractor = EXTRACTORS.get(source_path.suffix.lower())
            if not extractor:
                logger.warning("No extractor registered for %s", source_path)
                ingest_summary['skipped_files'] += 1
                continue
            chunks = extractor(source_path, source_id)

        if not chunks:
            logger.info("No textual content extracted from %s", source_path)
            ingest_summary['skipped_files'] += 1
            continue

        embeddings = await embed_chunks(openai_service, chunks)
        for chunk, embedding in zip(chunks, embeddings):
            metadata = {
                'chunk_id': chunk.chunk_id,
                'source_path': source_id,
                'source_name': source_path.stem,
                'content': chunk.text,
                **chunk.metadata,
            }
            new_embeddings.append(embedding)
            new_metadata.append(metadata)

        ingest_summary['indexed_files'] += 1
        ingest_summary['chunks_indexed'] += len(chunks)
        new_manifest[source_id] = {
            'checksum': checksum,
            'chunk_count': len(chunks),
            'updated_at': _utc_now_iso(),
        }

    store.overwrite(new_embeddings, new_metadata)
    store.save_manifest(new_manifest)

    ingest_summary['total_chunks'] = len(new_metadata)
    ingest_summary['total_files'] = len(sources)
    return ingest_summary


async def ingest_sources(
    sources: Sequence[Path],
    vector_path: Optional[Path] = None,
    workspace_root: Optional[Path] = None,
) -> Dict[str, object]:
    sources = [s if isinstance(s, Path) else Path(s) for s in sources]
    if not app_config.settings.rag_enabled:
        logger.warning("RAG ingestion requested but RAG is disabled via configuration")
        return {
            'indexed_files': 0,
            'reused_files': 0,
            'chunks_indexed': 0,
            'chunks_reused': 0,
            'skipped_files': len(sources),
            'total_chunks': 0,
            'total_files': len(sources),
            'status': 'rag_disabled',
        }
    workspace_root = workspace_root or Path.cwd()
    vector_path = vector_path or Path(app_config.settings.rag_vector_path)

    store = LocalVectorStore(vector_path)
    manifest = store.load_manifest()
    existing_groups = _group_existing_embeddings(store)
    embeddings_matrix, existing_metadata = store.dump()

    openai_service = OpenAIService()
    ingest_summary = {
        'indexed_files': 0,
        'reused_files': 0,
        'chunks_indexed': 0,
        'chunks_reused': 0,
        'skipped_files': 0,
    }

    new_embeddings: List[List[float]] = []
    new_metadata: List[Dict] = []
    new_manifest: Dict[str, Dict] = {}

    existing_vectors = embeddings_matrix

    for source in sources:
        source_path = source.resolve()
        source_id = _normalise_source_id(source_path, workspace_root)
        checksum = compute_checksum(source_path)
        manifest_entry = manifest.get(source_id)
        unchanged = manifest_entry and manifest_entry.get('checksum') == checksum

        if unchanged and source_id in existing_groups:
            # Reuse existing vectors
            for idx in existing_groups[source_id]:
                embedding = existing_vectors[idx].tolist()
                metadata = existing_metadata[idx]
                new_embeddings.append(embedding)
                new_metadata.append(metadata)
            ingest_summary['reused_files'] += 1
            ingest_summary['chunks_reused'] += len(existing_groups[source_id])
            new_manifest[source_id] = {
                'checksum': checksum,
                'chunk_count': len(existing_groups[source_id]),
                'updated_at': _utc_now_iso(),
            }
            continue

        extractor = EXTRACTORS.get(source_path.suffix.lower())
        if not extractor:
            logger.warning("No extractor registered for %s", source_path)
            ingest_summary['skipped_files'] += 1
            continue

        chunks = extractor(source_path, source_id)
        if not chunks:
            logger.info("No textual content extracted from %s", source_path)
            ingest_summary['skipped_files'] += 1
            continue

        embeddings = await embed_chunks(openai_service, chunks)
        for chunk, embedding in zip(chunks, embeddings):
            metadata = {
                'chunk_id': chunk.chunk_id,
                'source_path': source_id,
                'source_name': source_path.stem,
                'content': chunk.text,
                **chunk.metadata,
            }
            new_embeddings.append(embedding)
            new_metadata.append(metadata)

        ingest_summary['indexed_files'] += 1
        ingest_summary['chunks_indexed'] += len(chunks)
        new_manifest[source_id] = {
            'checksum': checksum,
            'chunk_count': len(chunks),
            'updated_at': _utc_now_iso(),
        }

    store.overwrite(new_embeddings, new_metadata)
    store.save_manifest(new_manifest)

    ingest_summary['total_chunks'] = len(new_metadata)
    ingest_summary['total_files'] = len(sources)
    return ingest_summary


def ingest_from_cli(paths: Sequence[str], vector_path: Optional[str] = None) -> Dict[str, object]:
    source_paths = [Path(p) for p in paths]
    files = collect_source_files(source_paths)
    if not files:
        raise RuntimeError("No source files discovered for ingestion")

    async def _run() -> Dict[str, object]:
        return await ingest_sources(files, Path(vector_path) if vector_path else None)

    return asyncio.run(_run())


__all__ = [
    'DocumentChunk',
    'collect_source_files',
    'ingest_sources',
    'ingest_from_cli',
]






