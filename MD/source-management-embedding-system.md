# Source Management + Embedding Retrieval System

> **Author**: Claude Code Assistant  
> **Date**: 2025-01-09  
> **Purpose**: Design document for implementing a comprehensive source management system with OpenAI embedding-based retrieval for the German learning platform.

---

## ðŸŽ¯ Overview

This system extends your existing audio infrastructure to support **multiple media types** (PDF, video, audio, text) with **AI-powered semantic search** capabilities. Users can upload learning materials and retrieve relevant content through natural language queries using OpenAI embeddings.

### Core Value Proposition
- ðŸ“š **Unified Content Management**: Single system for all learning materials
- ðŸ” **Semantic Search**: Find content by meaning, not just keywords
- ðŸŽ¯ **German Learning Optimized**: CEFR filtering, relevance scoring
- âš?**Cost Effective**: Smart caching and efficient embedding storage
- ðŸ”„ **Extensible**: Built on your existing patterns and architecture

---

## ðŸ—ï¸?System Architecture

```
Source Management + Embedding System
â”œâ”€â”€ ðŸ“ Content Pipeline
â”?  â”œâ”€â”€ Multi-format Upload (PDF, MP4, MP3, TXT)
â”?  â”œâ”€â”€ Content Extraction (text, transcripts, metadata)
â”?  â”œâ”€â”€ Intelligent Chunking (paragraphs, timestamps, pages)
â”?  â””â”€â”€ Embedding Generation (OpenAI text-embedding-3-small)
â”?
â”œâ”€â”€ ðŸ’¾ Storage Layer
â”?  â”œâ”€â”€ File Storage (extends existing data/ directory)
â”?  â”œâ”€â”€ Source Metadata (SQLite with learning context)
â”?  â”œâ”€â”€ Content Chunks (with reference markers)
â”?  â””â”€â”€ Vector Embeddings (binary storage for efficiency)
â”?
â”œâ”€â”€ ðŸ” Retrieval Engine
â”?  â”œâ”€â”€ Semantic Search (vector similarity)
â”?  â”œâ”€â”€ Hybrid Search (semantic + keyword)
â”?  â”œâ”€â”€ Context Filtering (CEFR, topics, file types)
â”?  â””â”€â”€ Relevance Ranking (German learning optimized)
â”?
â””â”€â”€ ðŸ“Š Analytics & Optimization
    â”œâ”€â”€ Search Query Logging
    â”œâ”€â”€ Usage Pattern Analysis
    â””â”€â”€ Performance Monitoring
```

---

## ðŸ“Š Database Schema

### Core Tables

#### `sources` - Main Content Repository
```sql
CREATE TABLE sources (
    id INTEGER PRIMARY KEY,
    title TEXT NOT NULL,
    description TEXT,
    file_path TEXT NOT NULL,
    file_type TEXT NOT NULL,           -- pdf, mp4, mp3, txt
    mime_type TEXT,
    file_size INTEGER,
    
    -- German Learning Context
    difficulty_level TEXT,             -- A1, A2, B1, B2, C1, C2
    language TEXT DEFAULT 'de',
    topic_tags JSON,                   -- ["grammar", "vocabulary", "conversation"]
    
    -- Processing Status
    processing_status TEXT DEFAULT 'pending',  -- pending, processing, completed, error
    content_extracted TEXT,            -- Full text content
    total_chunks INTEGER DEFAULT 0,
    
    -- Ownership & Timestamps
    user_id INTEGER REFERENCES users(id),
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
```

#### `source_chunks` - Embedded Content Pieces
```sql
CREATE TABLE source_chunks (
    id INTEGER PRIMARY KEY,
    source_id INTEGER REFERENCES sources(id),
    
    -- Content
    content TEXT NOT NULL,             -- The actual text chunk
    chunk_index INTEGER,               -- Order in the source
    
    -- Context References
    page_number INTEGER,               -- For PDFs
    timestamp_start REAL,              -- For audio/video (seconds)
    timestamp_end REAL,
    
    -- Embeddings
    embedding BLOB,                    -- Binary stored numpy array
    embedding_model TEXT DEFAULT 'text-embedding-3-small',
    
    -- Quality Metrics
    chunk_size INTEGER,                -- Character count
    relevance_score REAL,              -- German learning relevance (0.0-1.0)
    
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
```

#### `search_queries` - Analytics & Caching
```sql
CREATE TABLE search_queries (
    id INTEGER PRIMARY KEY,
    user_id INTEGER REFERENCES users(id),
    query_text TEXT NOT NULL,
    query_embedding BLOB,              -- Cached query embedding
    results_count INTEGER,
    
    -- Search Configuration
    search_type TEXT,                  -- semantic, hybrid, keyword
    difficulty_filter TEXT,
    topic_filter JSON,
    
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
```

---

## âš™ï¸ Core Services

### 1. EmbeddingService (`app/services/embedding_service.py`)

**Purpose**: Handle OpenAI API interactions and embedding management

**Key Methods**:
```python
async def generate_embedding(text: str) -> np.ndarray
    # Generate embedding using OpenAI text-embedding-3-small
    # Cost: ~$0.00002 per 1K tokens

def serialize_embedding(embedding: np.ndarray) -> bytes
    # Convert numpy array to binary for SQLite storage
    # Saves ~75% storage space vs JSON

async def process_source_embeddings(source_id: int, chunk_strategy: str)
    # Full pipeline: extract â†?chunk â†?embed â†?store
    # Handles PDF, audio, video, text formats

def cosine_similarity(emb1: np.ndarray, emb2: np.ndarray) -> float
    # Calculate similarity between embeddings
    # Returns 0.0 (no similarity) to 1.0 (identical)
```

**Chunking Strategies**:
- **Paragraph**: Split by double newlines (good for articles, PDFs)
- **Sentence**: Split by periods (good for conversational content)
- **Time-based**: Fixed duration segments (good for audio/video)
- **Smart**: Adaptive based on content type

### 2. RetrievalService (`app/services/retrieval_service.py`)

**Purpose**: Provide intelligent search capabilities

**Search Types**:

#### Semantic Search
```python
await retrieval_service.semantic_search(
    query="Wie konjugiert man deutsche Verben?",
    limit=10,
    difficulty_filter="A2",
    similarity_threshold=0.7
)
# Returns content chunks most similar in meaning
```

#### Hybrid Search
```python
await retrieval_service.hybrid_search(
    query="deutsche Grammatik",
    semantic_weight=0.7,  # Prefer meaning
    keyword_weight=0.3    # Include exact matches
)
# Combines semantic understanding + keyword matching
```

**Relevance Scoring**:
- German language indicators boost (+0.05 per indicator)
- Optimal chunk length preference
- CEFR level matching
- Topic tag alignment
- User interaction history (future enhancement)

---

## ðŸš€ API Endpoints

### Source Management

#### Upload New Source
```http
POST /sources/upload
Content-Type: multipart/form-data

file: [binary file data]
title: "Deutsche Grammatik Grundlagen"
description: "Comprehensive German grammar guide"
difficulty_level: "B1"
topic_tags: ["grammar", "verbs", "cases"]
chunk_strategy: "paragraph"
```

**Response**:
```json
{
  "success": true,
  "source_id": 123,
  "message": "Source uploaded and processing started",
  "processing_status": "processing"
}
```

#### List User Sources
```http
GET /sources/?skip=0&limit=20&difficulty_filter=A2&topic_filter=grammar
```

**Response**:
```json
{
  "sources": [
    {
      "id": 123,
      "title": "Deutsche Grammatik Grundlagen",
      "file_type": "pdf",
      "difficulty_level": "B1",
      "topic_tags": ["grammar", "verbs"],
      "processing_status": "completed",
      "total_chunks": 45,
      "created_at": "2025-01-09T10:00:00Z"
    }
  ],
  "total": 1
}
```

### Search & Retrieval

#### Semantic Search
```http
POST /sources/search
Content-Type: application/json

{
  "query": "Wie bildet man das Perfekt?",
  "search_type": "semantic",
  "limit": 10,
  "difficulty_filter": "A2",
  "topic_filter": ["grammar", "verbs"],
  "similarity_threshold": 0.75
}
```

**Response**:
```json
{
  "query": "Wie bildet man das Perfekt?",
  "search_type": "semantic",
  "results": [
    {
      "chunk_id": 456,
      "source_id": 123,
      "source_title": "Deutsche Grammatik Grundlagen",
      "content": "Das Perfekt wird mit haben oder sein + Partizip II gebildet. Beispiel: Ich habe gegessen, Er ist gekommen.",
      "similarity_score": 0.89,
      "page_number": 15,
      "difficulty_level": "A2",
      "topic_tags": ["grammar", "verbs"],
      "file_type": "pdf"
    }
  ],
  "total": 1
}
```

---

## ðŸ’¡ Usage Examples

### 1. Upload Learning Material

```python
# User uploads a German textbook PDF
curl -X POST "http://localhost:8000/sources/upload" \
  -H "Authorization: Bearer $JWT_TOKEN" \
  -F "file=@deutsche_grammatik.pdf" \
  -F "title=Deutsche Grammatik Komplett" \
  -F "description=VollstÃ¤ndiges Grammatikbuch fÃ¼r A1-B2" \
  -F "difficulty_level=B1" \
  -F "topic_tags=[\"grammar\", \"exercises\", \"examples\"]" \
  -F "chunk_strategy=paragraph"
```

**System Process**:
1. âœ?Save PDF to `data/sources/`
2. âœ?Extract text content using pypdf
3. âœ?Split into paragraphs (45 chunks created)
4. âœ?Generate embeddings for each chunk (~$0.50 API cost)
5. âœ?Store embeddings as binary data in SQLite
6. âœ?Mark source as `completed`

### 2. Find Relevant Content

```python
# User asks about German perfect tense
POST /sources/search
{
  "query": "How do I form the perfect tense in German?",
  "search_type": "semantic",
  "difficulty_filter": "A2"
}
```

**System Process**:
1. âœ?Generate query embedding (~$0.00002 cost)
2. âœ?Calculate similarity with all chunks
3. âœ?Filter by CEFR level (A2)
4. âœ?Rank by similarity score
5. âœ?Return top matches with context

**User Gets**:
- Relevant text chunks about perfect tense
- Page numbers for reference
- Source material identification
- Confidence scores

### 3. Multi-Modal Learning

```python
# Upload video with German conversation
curl -X POST "http://localhost:8000/sources/upload" \
  -F "file=@german_conversation_A1.mp4" \
  -F "title=Daily Conversation A1" \
  -F "difficulty_level=A1" \
  -F "topic_tags=[\"conversation\", \"daily_life\"]" \
  -F "chunk_strategy=time_based"
```

**System Process**:
1. âœ?Extract audio track
2. âœ?Use Whisper API for transcription
3. âœ?Chunk by time segments (5-second intervals)
4. âœ?Generate embeddings for each segment
5. âœ?Link chunks to timestamps for playback

**User Benefits**:
- Search video content by topic
- Jump to relevant moments
- Find similar conversations across materials

---

## ðŸ“ˆ Cost Analysis

### OpenAI API Costs

#### Embedding Generation (text-embedding-3-small)
- **Price**: $0.00002 per 1K tokens
- **Example**: 100-page PDF â‰?100,000 tokens â‰?$2.00
- **Optimization**: Cache all embeddings, never regenerate

#### Usage Scenarios
| Content Type | Size | Chunks | Est. Cost |
|--------------|------|---------|-----------|
| PDF Book | 200 pages | 400 chunks | $4.00 |
| Audio Course | 60 minutes | 720 chunks | $3.60 |
| Text Article | 5,000 words | 50 chunks | $0.20 |
| Video Lesson | 30 minutes | 360 chunks | $1.80 |

#### Monthly Usage Estimate
- **Heavy User**: 20 documents/month â‰?$20-40
- **Normal User**: 5 documents/month â‰?$5-10
- **Light User**: 2 documents/month â‰?$2-5

### Storage Requirements

#### Binary Embedding Storage
- **Per Embedding**: 1536 floats Ã— 4 bytes = 6.1 KB
- **1000 chunks**: ~6 MB storage
- **SQLite Efficiency**: 75% smaller than JSON storage

---

## ðŸ”§ Implementation Guide

### Phase 1: Core Infrastructure (Week 1-2)

1. **Database Setup**
```bash
# Add new models to alembic migration
uv run alembic revision --autogenerate -m "Add source management tables"
uv run alembic upgrade head
```

2. **Install Dependencies**
```bash
uv add numpy
uv add pypdf  # For PDF processing
uv add python-multipart  # For file uploads
```

3. **Service Implementation**
- âœ?Create `EmbeddingService`
- âœ?Create `RetrievalService`
- âœ?Add to existing `OpenAIService`

### Phase 2: API Endpoints (Week 2-3)

1. **Source Management**
- âœ?Upload endpoint with validation
- âœ?List/filter sources
- âœ?Source detail view
- âœ?Delete/reprocess options

2. **Search Functionality**
- âœ?Semantic search endpoint
- âœ?Hybrid search option
- âœ?Result formatting and pagination

### Phase 3: Frontend Integration (Week 3-4)

1. **Vue Components**
```typescript
// Source upload component
<SourceUpload 
  @uploaded="refreshSources"
  :allowedTypes="['pdf', 'mp3', 'mp4', 'txt']"
/>

// Search interface
<SemanticSearch
  :filters="{ difficulty: 'A2', topics: ['grammar'] }"
  @results="displayResults"
/>
```

2. **Integration with Existing UI**
- Add to main navigation
- Integrate with learning dashboard
- Connect to SRS system for found content

### Phase 4: Advanced Features (Week 4-6)

1. **Content Processing**
- Audio transcription with Whisper
- Video frame analysis
- PDF table extraction

2. **Learning Integration**
- Auto-generate questions from chunks
- Connect to exam system
- SRS card creation from search results

---

## ðŸ›¡ï¸?Security & Privacy

### Data Protection
- **User Isolation**: Sources only accessible by owner
- **File Validation**: Strict MIME type checking
- **Content Sanitization**: Clean extracted text
- **Embedding Anonymization**: No personal data in embeddings

### API Security
- **JWT Authentication**: Extends existing auth system
- **Rate Limiting**: Prevent embedding API abuse
- **File Size Limits**: Reasonable upload restrictions
- **Input Validation**: Sanitize all user inputs

### Privacy Considerations
- **Local Storage**: All files stored locally (no cloud dependency)
- **Deletion**: Complete removal of source + embeddings
- **Anonymization**: Search queries can be anonymized
- **GDPR Compliance**: Full data export/deletion support

---

## ðŸš€ Future Enhancements

### Phase 2 Features

#### Advanced Content Processing
- **OCR Integration**: Extract text from scanned PDFs/images
- **Language Detection**: Auto-detect source language
- **Translation Pipeline**: Translate non-German sources
- **Content Validation**: Quality scoring for learning materials

#### Smart Learning Features
- **Personalized Ranking**: Learn from user interactions
- **Concept Mapping**: Link related topics across sources
- **Progress Tracking**: Mark content as learned/reviewed
- **Recommendation Engine**: Suggest relevant materials

#### Integration Expansions
- **Exam Generation**: Create questions from source content
- **SRS Integration**: Auto-add vocabulary from searches
- **Chat Integration**: RAG-powered German learning assistant
- **Export Features**: Share search results, create study guides

### Technical Improvements

#### Performance Optimizations
- **Vector Database**: Migrate to specialized vector DB (Qdrant, Pinecone)
- **Background Processing**: Async embedding generation
- **Caching Layer**: Redis for frequent searches
- **Compression**: Optimize embedding storage

#### Advanced Search
- **Multi-modal Search**: Image + text queries
- **Temporal Search**: Find content by time period
- **Similar Content**: Find documents like this one
- **Cross-lingual Search**: Query in English, find German content

---

## ðŸ“‹ Development Checklist

### Backend Implementation
- [ ] Database models and migrations
- [ ] EmbeddingService with OpenAI integration
- [ ] RetrievalService with similarity search
- [ ] Source management API endpoints
- [ ] Search API endpoints
- [ ] File upload handling
- [ ] Error handling and logging

### Frontend Integration
- [ ] Source upload component
- [ ] Source library view
- [ ] Search interface
- [ ] Search results display
- [ ] Integration with existing auth
- [ ] Mobile-responsive design

### Testing & Quality
- [ ] Unit tests for embedding generation
- [ ] Integration tests for search functionality
- [ ] End-to-end upload/search workflow
- [ ] Performance testing with large documents
- [ ] Cost monitoring and alerts

### Documentation & Deployment
- [ ] API documentation updates
- [ ] User guide for source management
- [ ] Docker configuration updates
- [ ] Production deployment guide
- [ ] Monitoring and alerting setup

---

## ðŸŽ“ Learning Benefits

### For Students
- **Contextual Learning**: Find exactly relevant content
- **Multi-source Study**: Combine textbooks, videos, audio
- **Progressive Discovery**: Content matches learning level
- **Efficient Review**: Quick access to specific topics

### for Teachers/Content Creators
- **Content Organization**: Systematic material management
- **Usage Analytics**: See what students search for
- **Gap Analysis**: Identify missing content areas
- **Quality Assessment**: Relevance scoring for materials

### For the Platform
- **Content Intelligence**: Understand user needs
- **Automated Curation**: Surface best content
- **Learning Optimization**: Data-driven improvements
- **Scalable Architecture**: Handle growing content library

---

## ðŸ’¬ Conclusion

This source management system transforms your German learning platform from a dictionary tool into a comprehensive **knowledge discovery engine**. By combining your existing strengths (OpenAI integration, user management, German focus) with modern embedding technology, users can now:

1. **Upload** any learning material (PDF, video, audio, text)
2. **Search** using natural language queries
3. **Discover** relevant content through semantic understanding
4. **Learn** more effectively with contextualized results

The system is designed to be **cost-effective** (caching, efficient storage), **user-friendly** (extends existing patterns), and **scalable** (handles growing content libraries).

**Next Steps**: Choose which phase to implement first, and I can help you build the specific components in detail.
