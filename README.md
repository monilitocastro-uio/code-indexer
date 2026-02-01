# Semantic Codebase Indexer

A powerful semantic codebase indexer inspired by Cursor's approach, using Merkle trees for efficient change detection and embeddings for semantic search.

## Features

- **🌳 Merkle Tree-based Change Detection**: Efficiently tracks file changes to minimize reindexing
- **🧩 AST-based Code Chunking**: Intelligently splits code at semantic boundaries using tree-sitter
- **🔍 Semantic Search**: Find relevant code using natural language queries
- **⚡ Incremental Updates**: Only reindex changed files
- **🗄️ Vector Database**: Uses ChromaDB for fast similarity search
- **🤖 OpenAI Embeddings**: Leverages OpenAI's embedding models for high-quality code understanding
- **🎯 Multi-language Support**: Python, JavaScript, TypeScript, and more

## How It Works

Based on the article "[How Cursor Indexes Codebases Fast](https://read.engineerscodex.com/p/how-cursor-indexes-codebases-fast)", this indexer implements:

1. **Code Chunking**: Uses AST parsing (via tree-sitter) to split code into semantic chunks
2. **Merkle Tree Construction**: Builds a hash tree of your codebase for efficient change detection
3. **Embedding Generation**: Creates vector embeddings for each code chunk using OpenAI's API
4. **Vector Storage**: Stores embeddings in ChromaDB for fast similarity search
5. **Incremental Updates**: Compares Merkle trees to identify and reindex only changed files

## Installation

### Prerequisites

- Python 3.9+
- OpenAI API key

### Setup

1. Clone the repository:
```bash
git clone <repository-url>
cd cursor-indexing
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

Or using Poetry:
```bash
poetry install
```

3. Configure environment:
```bash
cp .env.example .env
# Edit .env and add your OpenAI API key
```

## Usage

### Index a Codebase

```bash
python -m src.cli index /path/to/your/codebase
```

Options:
- `--db-path`: Custom database path (default: `./data/vector_db`)
- `--force`: Force complete reindexing
- `--api-key`: Override OpenAI API key from environment

### Search the Codebase

```bash
python -m src.cli search "how does authentication work" --codebase /path/to/your/codebase
```

Options:
- `--n-results`: Number of results to return (default: 10)
- `--file-filter`: Filter results by file path
- `--db-path`: Custom database path

### View Statistics

```bash
python -m src.cli stats --codebase /path/to/your/codebase
```

### Clear Index

```bash
python -m src.cli clear --codebase /path/to/your/codebase
```

## REST API Server

For integration with custom clients or web applications, you can run the API server:

```bash
# Start the API server
uvicorn src.api:app --host 0.0.0.0 --port 8000

# Or with auto-reload for development
uvicorn src.api:app --reload --port 8000
```

The API will be available at `http://localhost:8000` with:
- **Interactive docs**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

### API Usage Examples

**Index a codebase:**
```bash
curl -X POST http://localhost:8000/index \
  -H "X-API-Key: sk-your-openai-key" \
  -H "Content-Type: application/json" \
  -d '{"codebase_path": "/path/to/code", "force_reindex": false}'
```

**Search:**
```bash
curl -X POST http://localhost:8000/search \
  -H "X-API-Key: sk-your-openai-key" \
  -H "Content-Type: application/json" \
  -d '{"codebase_path": "/path/to/code", "query": "authentication", "n_results": 5}'
```

**Get stats:**
```bash
curl -X POST http://localhost:8000/stats \
  -H "Content-Type: application/json" \
  -d '{"codebase_path": "/path/to/code"}'
```

See [API_USAGE.md](API_USAGE.md) for complete API documentation, client examples in Python/JavaScript, and more.

## Programmatic Usage

```python
from src.indexer import CodebaseIndexer
from src.embeddings import EmbeddingGenerator

# Initialize indexer
indexer = CodebaseIndexer(
    codebase_path="/path/to/codebase",
    db_path="./data/vector_db"
)

# Index the codebase
stats = indexer.index_codebase()
print(f"Indexed {stats['total_chunks']} chunks from {stats['total_files']} files")

# Search
results = indexer.search("authentication logic", n_results=5)
for result in results:
    print(f"File: {result['metadata']['file_path']}")
    print(f"Lines: {result['metadata']['start_line']}-{result['metadata']['end_line']}")
    print(f"Content: {result['content'][:200]}...")
```

## Architecture

### Components

1. **MerkleTree** (`src/merkle_tree.py`)
   - Builds hierarchical hash tree of codebase
   - Efficiently detects changes between indexing runs
   - Saves/loads tree state for comparison

2. **CodeChunker** (`src/chunker.py`)
   - Uses tree-sitter for AST parsing
   - Splits code at semantic boundaries (functions, classes, etc.)
   - Supports Python, JavaScript, TypeScript, TSX
   - Falls back to line-based chunking for unsupported files

3. **EmbeddingGenerator** (`src/embeddings.py`)
   - Generates embeddings using OpenAI's API
   - Supports batch processing for efficiency
   - Optional local embedding support (sentence-transformers)

4. **VectorDatabase** (`src/vector_db.py`)
   - Wraps ChromaDB for vector storage
   - Provides semantic search capabilities
   - Supports metadata filtering

5. **CodebaseIndexer** (`src/indexer.py`)
   - Orchestrates the entire indexing pipeline
   - Manages incremental updates using Merkle trees
   - Provides high-level API for indexing and searching

## Configuration

Edit `.env` file:

```env
# OpenAI API Configuration
OPENAI_API_KEY=your_api_key_here

# Vector Database Configuration
VECTOR_DB_PATH=./data/vector_db

# Indexing Configuration
CHUNK_SIZE=1000
CHUNK_OVERLAP=200
UPDATE_INTERVAL=600  # seconds (10 minutes)
```

## Supported File Types

- Python (`.py`)
- JavaScript (`.js`, `.jsx`)
- TypeScript (`.ts`, `.tsx`)
- Markdown (`.md`)
- Text files (`.txt`)

## Performance

- **Change Detection**: O(log n) using Merkle trees
- **Chunking**: Depends on file size and AST complexity
- **Embedding Generation**: ~100 chunks per API request (batched)
- **Search**: Sub-second for most codebases using vector similarity

## Limitations

- Requires OpenAI API key (unless using local embeddings)
- Large codebases may take time for initial indexing
- Embedding costs scale with codebase size
- Tree-sitter parsers may not support all language features

## Future Enhancements

- [ ] Support for more programming languages
- [ ] Git history integration
- [ ] Path obfuscation for privacy
- [ ] Web UI for searching
- [ ] Incremental update scheduling (every 10 minutes)
- [ ] Custom embedding models
- [ ] Code deduplication
- [ ] Multi-codebase indexing

## References

- [How Cursor Indexes Codebases Fast](https://read.engineerscodex.com/p/how-cursor-indexes-codebases-fast)
- [Tree-sitter Documentation](https://tree-sitter.github.io/tree-sitter/)
- [ChromaDB Documentation](https://docs.trychroma.com/)
- [OpenAI Embeddings API](https://platform.openai.com/docs/guides/embeddings)

## License

MIT License

## Contributing

Contributions are welcome! Please open an issue or submit a pull request.
