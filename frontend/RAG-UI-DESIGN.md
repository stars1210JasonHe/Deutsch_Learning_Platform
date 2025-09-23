# RAG Frontend Experience Concept

## Goals
- Help learners browse documents by category (grammar, vocabulary, exercises …)
- Let them launch a chat-style Q&A that hits the existing RAG backend
- Show rich answers with citations (chunk snippets, page numbers) so users trust the response
- Allow direct inspection of the source document/chunk for follow-up or manual study

---

## Information Architecture

### 1. Library Overview
- **Left Sidebar**
  - Category list (chips or tree) with counts (e.g., Grammar (3), Vocabulary (4))
  - Search/Filter by tag or filename
- **Document Grid/List**
  - Card shows title, category, tags, last ingested date
  - Action buttons: “Open”, “Ask About This”, “View Chunks”

### 2. Document Detail
- Document metadata (category, tags, size, last refresh)
- Chunk list/table
  - Each chunk shows a short snippet, page number, chunk ID
  - “Ask follow-up about this chunk” button pre-fills the chat prompt with context filters
  - Optional slider for filtering by score or chunk length

### 3. Chat Workspace
- Two-pane layout
  - **Main panel**: chat messages (user + AI)
  - **Context panel** (collapsible): list of cited sources per answer
- Input box with optional filters drop-down (category, tags)
- Metadata for each AI reply:
  - Score bars for each chunk
  - Page number, document name, link to open chunk in Document Detail

### 4. Document Viewer (for PDF/Markdown)
- Render PDF pages (use PDF.js) or markdown preview
- Highlight referenced chunk sections when opened from chat

---

## Core Components
| Component | Purpose |
|-----------|---------|
| `CategorySidebar.vue` | Displays categories/tags, handles selection |
| `DocumentCatalog.vue` | Fetches `/api/rag/status`, renders document cards |
| `DocumentMeta.vue` | Shows metadata and chunk table with filters |
| `ChatWorkspace.vue` | Wraps chat history, input, and citations panel |
| `ChatMessage.vue` | Renders individual AI/user messages |
| `SourceList.vue` | Displays chunk details (score, page, link) |
| `PdfViewer.vue` | Renders PDFs, with support for chunk highlight |

---

## API Interactions
- `GET /api/rag/status`
  - Provides document catalog, categories, chunk counts
- `POST /api/rag/query`
  - Request body includes `question`, optional `filters`, `top_k`, `score_threshold`
  - Response: `{ answer, sources[], usage }`
- `POST /api/rag/refresh`
  - Admin-only; optionally pass `paths`
- Future: `GET /api/rag/document/<id>` to fetch chunk list/metadata

---

## State Management (Pinia Store)
- `useRagStore`
  - `documents` array (with category/tags)
  - `categories` derived map
  - `chatHistory` (array of { role, content, sources })
  - `loading` states for fetch/query
- Actions
  - `fetchStatus()`, `setCategoryFilter(category)`, `query(question, filters)`

---

## UX Flow
1. User lands on Library overview, picks a category → Document list filtered
2. Opens a document, reviews chunks, chooses “Ask about this document”
3. Chat workspace opens with a pinned context: question + automatic filter `category=…` or `source_path=…`
4. Answer shows, citations appear in side panel. User clicks a citation → Document viewer scrolls to page
5. User continues the conversation or switches document from sidebar

---

## Visual Direction
- Aim for minimalist, reading-friendly theme (light background, high-contrast text)
- Category chips color-coded; citations use subtle accent colors
- Chat bubbles: user (right align), AI (left align) with source badges

---

## Enhancements (Future)
- Save conversations per document
- “Favourite chunks” bookmarking
- Inline translation of cited sentences
- Upload interface for user-provided PDFs (admin gate)
- Confidence meter based on similarity scores

---

This design keeps the RAG model explainable—users always see where information came from, while the chat interface offers a friendly entry point.
