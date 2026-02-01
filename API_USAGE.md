# API Server Usage Guide

## Starting the Server

### Option 1: Using uvicorn directly
```bash
# Install dependencies first
pip install fastapi uvicorn[standard]

# Start the server
uvicorn src.api:app --host 0.0.0.0 --port 8000 --reload
```

### Option 2: Using Python
```bash
python -m src.api
```

### Option 3: Production deployment
```bash
# With multiple workers for production
uvicorn src.api:app --host 0.0.0.0 --port 8000 --workers 4
```

The API will be available at: `http://localhost:8000`

Interactive API docs: `http://localhost:8000/docs`

## API Authentication

The API requires an OpenAI API key for indexing and search operations. Provide it in one of two ways:

### Option 1: Environment Variable (Recommended)
```bash
export OPENAI_API_KEY=sk-your-key-here
uvicorn src.api:app --port 8000
```

### Option 2: X-API-Key Header
```bash
curl -X POST http://localhost:8000/search \
  -H "X-API-Key: sk-your-key-here" \
  -H "Content-Type: application/json" \
  -d '{"codebase_path": "/path/to/code", "query": "authentication"}'
```

## API Endpoints

### 1. Health Check
```bash
curl http://localhost:8000/
```

Response:
```json
{
  "service": "Semantic Codebase Indexer API",
  "status": "running",
  "version": "1.0.0",
  "docs": "/docs"
}
```

### 2. Index a Codebase
```bash
curl -X POST http://localhost:8000/index \
  -H "X-API-Key: sk-your-key-here" \
  -H "Content-Type: application/json" \
  -d '{
    "codebase_path": "/path/to/your/project",
    "force_reindex": false,
    "max_chunk_tokens": 1000
  }'
```

Response:
```json
{
  "success": true,
  "message": "Indexing completed successfully",
  "stats": {
    "files_processed": 42,
    "chunks_created": 156,
    "files_added": 5,
    "files_modified": 3,
    "files_deleted": 0
  }
}
```

Parameters:
- `codebase_path` (required): Path to the codebase directory
- `force_reindex` (optional): Force reindexing all files (default: false)
- `db_path` (optional): Custom database path
- `max_chunk_tokens` (optional): Max tokens per chunk (default: 1000)

### 3. Search Codebase
```bash
curl -X POST http://localhost:8000/search \
  -H "X-API-Key: sk-your-key-here" \
  -H "Content-Type: application/json" \
  -d '{
    "codebase_path": "/path/to/your/project",
    "query": "how does authentication work",
    "n_results": 5,
    "file_filter": "src/"
  }'
```

Response:
```json
{
  "success": true,
  "query": "how does authentication work",
  "count": 5,
  "results": [
    {
      "content": "def authenticate_user(username, password):\n    ...",
      "file_path": "src/auth.py",
      "start_line": 15,
      "end_line": 25,
      "node_type": "function_definition",
      "similarity": 0.89
    }
  ]
}
```

Parameters:
- `codebase_path` (required): Path to the codebase directory
- `query` (required): Search query in natural language
- `n_results` (optional): Number of results to return (default: 10)
- `file_filter` (optional): Filter results by file path pattern
- `db_path` (optional): Custom database path

### 4. Get Statistics
```bash
curl -X POST http://localhost:8000/stats \
  -H "Content-Type: application/json" \
  -d '{
    "codebase_path": "/path/to/your/project"
  }'
```

Response:
```json
{
  "success": true,
  "stats": {
    "total_chunks": 156,
    "unique_files": 42,
    "db_size_mb": 2.5
  }
}
```

### 5. Clear Index
```bash
curl -X POST http://localhost:8000/clear \
  -H "Content-Type: application/json" \
  -d '{
    "codebase_path": "/path/to/your/project"
  }'
```

Response:
```json
{
  "success": true,
  "message": "Index cleared for /path/to/your/project"
}
```

## Example Workflow

### 1. Start the server
```bash
export OPENAI_API_KEY=sk-your-key-here
uvicorn src.api:app --port 8000
```

### 2. Index your codebase (first time)
```bash
curl -X POST http://localhost:8000/index \
  -H "Content-Type: application/json" \
  -d '{
    "codebase_path": "/home/user/my-project",
    "force_reindex": false
  }'
```

### 3. Search for code
```bash
curl -X POST http://localhost:8000/search \
  -H "Content-Type: application/json" \
  -d '{
    "codebase_path": "/home/user/my-project",
    "query": "database connection pooling",
    "n_results": 5
  }'
```

### 4. Check stats
```bash
curl -X POST http://localhost:8000/stats \
  -H "Content-Type: application/json" \
  -d '{"codebase_path": "/home/user/my-project"}'
```

### 5. Update index (after code changes)
```bash
# Incremental update - only processes changed files
curl -X POST http://localhost:8000/index \
  -H "Content-Type: application/json" \
  -d '{
    "codebase_path": "/home/user/my-project",
    "force_reindex": false
  }'
```

## Interactive API Documentation

FastAPI automatically generates interactive documentation:

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

You can test all endpoints directly in the browser with the Swagger UI!

## Client Examples

### Python Client
```python
import requests

API_URL = "http://localhost:8000"
API_KEY = "sk-your-key-here"

# Index codebase
response = requests.post(
    f"{API_URL}/index",
    headers={"X-API-Key": API_KEY},
    json={
        "codebase_path": "/path/to/code",
        "force_reindex": False
    }
)
print(response.json())

# Search
response = requests.post(
    f"{API_URL}/search",
    headers={"X-API-Key": API_KEY},
    json={
        "codebase_path": "/path/to/code",
        "query": "authentication logic",
        "n_results": 5
    }
)
results = response.json()
for result in results["results"]:
    print(f"{result['file_path']}:{result['start_line']}")
    print(result["content"][:100])
```

### JavaScript/Node.js Client
```javascript
const axios = require('axios');

const API_URL = 'http://localhost:8000';
const API_KEY = 'sk-your-key-here';

async function searchCode(query) {
  const response = await axios.post(
    `${API_URL}/search`,
    {
      codebase_path: '/path/to/code',
      query: query,
      n_results: 5
    },
    {
      headers: {
        'X-API-Key': API_KEY,
        'Content-Type': 'application/json'
      }
    }
  );
  
  return response.data.results;
}

searchCode('authentication logic').then(results => {
  results.forEach(r => {
    console.log(`${r.file_path}:${r.start_line}`);
    console.log(r.content);
  });
});
```

## Error Handling

The API returns standard HTTP status codes:

- `200`: Success
- `400`: Bad request (invalid parameters)
- `401`: Unauthorized (missing/invalid API key)
- `404`: Not found (codebase path doesn't exist)
- `500`: Internal server error

Error response format:
```json
{
  "detail": "Error message here"
}
```

## Performance Tips

1. **Use incremental indexing**: Don't set `force_reindex: true` unless necessary
2. **Adjust chunk size**: Lower `max_chunk_tokens` for more granular chunks
3. **Use file filters**: Narrow search scope with `file_filter` parameter
4. **Multiple workers**: Run with `--workers 4` for production load
5. **Cache API key**: Use environment variable instead of header for better security

## CORS Configuration

The API has CORS enabled for all origins by default. For production, restrict this in [api.py](src/api.py):

```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://yourdomain.com"],  # Restrict origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```
