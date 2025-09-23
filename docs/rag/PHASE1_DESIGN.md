# RAG Phase 1 Design

## Context & Goals
- Ground key learning experiences (chat, translation help, study guides) in curated documents stored under `resources/` and `docs/`.
- Deliver a backend-first implementation that plugs into existing FastAPI services while staying extensible for future audio-to-text sources.
- Keep storage options flexible: default to a local vector store, but allow swapping in remote stores when deployments require container-friendly setups.

## Knowledge Sources (Phase 1)
- **Primary corpus**: PDF / DOCX / XLSX files provided in `resources/`, plus Markdown guides in `docs/` that improve user onboarding.
- **Future extensions**: Transcribed audio lessons and archived materials once text conversion is complete; design preserves hooks for additional MIME handlers.
- Maintain a manifest recording file hashes and ingest timestamps so unchanged content is skipped during refreshes.

## Storage Strategy
- Default vector index path: configurable setting (e.g., `RAG_VECTOR_PATH`) pointing outside the repo tree by default (`../rag_store/`), keeping large files out of Git and optional for Docker volume mounts.
- Implement a store interface in `app/services/rag/vector_store.py` with pluggable backends. Start with FAISS or Chroma for local development; add drivers for Qdrant / pgvector later without changing API calls.
- Persist chunk metadata (source path, document title, language level, tags) alongside vectors to support filtering.

## Ingestion Pipeline
1. CLI entry point `scripts/rag_ingest.py` with subcommands:
   - `scan`: list candidate files by extension (pdf, docx, xlsx, md).
   - `ingest`: chunk, embed, and upsert into the vector store.
   - `purge`: remove outdated entries when sources are deleted.
2. Chunking strategy:
   - Markdown/HTML: split by heading hierarchy with ~800 token windows and 100-token overlap.
   - PDF/DOCX: extract text via `pypdf` / `python-docx`; normalize whitespace and preserve section headers if available.
   - XLSX/CSV: convert rows into short fact statements tagged with sheet/topic metadata.
3. Embedding model: OpenAI `text-embedding-3-large` (configurable via `.env` as `RAG_EMBED_MODEL`). Use batch submission with rate limiting tied to OpenRouter settings.
4. Manifest file (`rag_manifest.json`) stored next to the vector index captures file checksum, chunk count, and last ingest time.

## Retrieval & API Layer
- New service module structure:
  - `app/services/rag/ingest.py`: reusable ingestion utilities invoked by the CLI and admin endpoints.
  - `app/services/rag/retriever.py`: handles query embedding, similarity search (MMR), and metadata filtering.
  - `app/services/rag/chains.py`: orchestrates prompt assembly and LLM call, returning answer + citations.
  - `app/schemas/rag.py`: request/response models (`RagQuery`, `RagAnswer`, `RagSource`).
- API endpoints added under `app/api/v1/rag.py`:
  - `POST /rag/query`: accepts user question, optional filters (level, document type), returns grounded answer with ranked sources.
  - `POST /rag/refresh`: protected admin route to trigger incremental ingest when files change.
- Integrate the query chain with the existing chat flow by adding a strategy selector in the chat service; route to RAG when queries need factual grounding.

## Prompting & Response Policy
- Prompt template (`app/services/rag/prompts.py`) instructs the LLM to:
  - Use provided context only; indicate when information is missing.
  - Cite each supporting chunk using document titles + page/section references.
  - Produce bilingual hints when source material allows (optional future enhancement).
- Responses include: `answer`, `citations` array (title, snippet, link/ref), and raw chunk IDs for debugging.

## Configuration & Operations
- `.env` additions: `RAG_ENABLED`, `RAG_EMBED_MODEL`, `RAG_VECTOR_PATH`, `RAG_TOP_K`, `RAG_SCORE_THRESHOLD`, `RAG_REFRESH_TOKEN` (for admin refresh auth).
- Add configuration loader in `app/core/settings.py` (pydantic model) and ensure defaults land in `.env.example`.
- Logging: structured logs for ingestion (files processed, chunk counts) and query latency; expose `/rag/status` health endpoint with index size + last refresh timestamp.
- Ingestion cadence: start with manual CLI runs; later integrate with Git hooks or scheduled jobs (e.g., cron, CI pipeline) once the process stabilizes.

## Security & Compliance
- Restrict `/rag/refresh` and future ingestion endpoints behind API key or JWT role; log all refresh actions.
- Sanitize extracted text (strip personally identifiable or sensitive data before storing).
- Provide a configuration flag to disable storage of raw chunk text if deployments require remote vector stores with stricter compliance.

## Open Questions & Next Steps
- Confirm final choice between FAISS vs. Chroma for local index; baseline implementation will abstract appropriately.
- Decide on metadata taxonomy (CEFR levels, topic tags) to enrich filters during retrieval.
- Evaluate size limits for `resources/`; if very large, consider streaming ingestion or external object storage integration in Phase 2.
- After backend endpoints stabilize, design a frontend experience (citations, admin refresh UI) and define how audio transcripts enter the pipeline.
