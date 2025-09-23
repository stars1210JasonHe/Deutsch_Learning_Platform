# RAG Test Suite

This directory contains comprehensive tests for the RAG (Retrieval-Augmented Generation) system.

## Test Files Overview

### 1. `test_1_config.py` - Configuration Tests
- Tests RAG configuration settings and defaults
- Validates parameter ranges and types
- Checks OpenAI API key availability

### 2. `test_2_vector_store.py` - Vector Store Tests
- Tests LocalVectorStore functionality
- Embedding storage and retrieval
- Similarity search operations
- Data persistence and reload
- Manifest operations

### 3. `test_3_ingestion.py` - Document Ingestion Tests
- File collection from directories
- Text chunking strategies
- Document extraction (Markdown, PDF, DOCX, etc.)
- Checksum computation
- Full ingestion pipeline with mocked dependencies

### 4. `test_4_retriever.py` - Retriever Tests
- RagRetriever initialization and configuration
- Query embedding and similarity search
- Metadata filtering functionality
- Parameter validation and edge cases
- Status reporting

### 5. `test_5_chains.py` - Chain Integration Tests
- RagChain orchestration
- Prompt construction and LLM integration
- Source metadata extraction
- Error handling and edge cases
- Response format handling

### 6. `test_6_api.py` - API Endpoint Tests
- `/rag/query` endpoint functionality
- `/rag/status` endpoint
- `/rag/refresh` admin endpoint
- Request validation and error handling
- Authentication and authorization

## Running the Tests

### Run all RAG tests:
```bash
pytest tests/rag/ -v
```

### Run tests by category:
```bash
# Configuration tests
pytest tests/rag/test_1_config.py -v

# Vector store tests
pytest tests/rag/test_2_vector_store.py -v

# Ingestion tests
pytest tests/rag/test_3_ingestion.py -v

# Retriever tests
pytest tests/rag/test_4_retriever.py -v

# Chain integration tests
pytest tests/rag/test_5_chains.py -v

# API tests
pytest tests/rag/test_6_api.py -v
```

### Run specific test:
```bash
pytest tests/rag/test_1_config.py::TestRAGConfiguration::test_rag_config_defaults -v
```

## Test Dependencies

Most tests use mocked dependencies to avoid external API calls:
- OpenAI API calls are mocked
- Vector store operations can use temporary directories
- File system operations use temporary workspaces

## Test Coverage Areas

✅ **Configuration Management**
- Settings validation
- Environment variable handling
- Parameter range checking

✅ **Vector Operations**
- Embedding storage and retrieval
- Cosine similarity search
- Data persistence

✅ **Document Processing**
- Multi-format support (PDF, DOCX, Markdown, etc.)
- Text chunking with overlap
- Metadata extraction

✅ **Retrieval System**
- Semantic search
- Filtering and ranking
- Query optimization

✅ **Integration Layer**
- End-to-end RAG pipeline
- Prompt engineering
- Response formatting

✅ **API Layer**
- REST endpoint functionality
- Request/response validation
- Error handling

## Mock Strategy

Tests extensively use mocking to:
1. Avoid external API costs
2. Ensure deterministic test results
3. Test error conditions safely
4. Speed up test execution

Key mocked components:
- `OpenAIService` for embedding and chat completions
- `LocalVectorStore` for vector operations (when appropriate)
- File system operations for ingestion tests
- Configuration settings via `patch('app.core.config.settings')`

## Before Running Tests

1. Ensure test dependencies are installed:
   ```bash
   pip install pytest pytest-asyncio
   ```

2. Set up test environment variables if needed:
   ```bash
   export OPENAI_API_KEY="test_key"  # or use .env file
   ```

3. Create test data directories if testing with real files:
   ```bash
   mkdir -p tests/rag/fixtures
   ```

## Test Data

Tests create their own temporary test data and clean up afterward. No persistent test data is required.