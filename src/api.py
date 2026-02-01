"""
REST API server for the semantic codebase indexer.
Provides HTTP endpoints for indexing, searching, and managing codebases.
"""
from fastapi import FastAPI, HTTPException, Header, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from pathlib import Path
import os

from .indexer import CodebaseIndexer
from .embeddings import EmbeddingGenerator


app = FastAPI(
    title="Semantic Codebase Indexer API",
    description="Fast semantic code search with Merkle tree-based change detection",
    version="1.0.0"
)

# Enable CORS for web clients
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Request/Response Models
class IndexRequest(BaseModel):
    codebase_path: str = Field(..., description="Path to the codebase to index")
    force_reindex: bool = Field(False, description="Force complete reindexing")
    db_path: Optional[str] = Field(None, description="Custom database path")
    max_chunk_tokens: int = Field(1000, description="Maximum tokens per chunk")


class SearchRequest(BaseModel):
    codebase_path: str = Field(..., description="Path to the codebase to search")
    query: str = Field(..., description="Search query")
    n_results: int = Field(10, description="Number of results to return")
    file_filter: Optional[str] = Field(None, description="Filter results by file path")
    db_path: Optional[str] = Field(None, description="Custom database path")


class StatsRequest(BaseModel):
    codebase_path: str = Field(..., description="Path to the codebase")
    db_path: Optional[str] = Field(None, description="Custom database path")


class ClearRequest(BaseModel):
    codebase_path: str = Field(..., description="Path to the codebase")
    db_path: Optional[str] = Field(None, description="Custom database path")


class IndexResponse(BaseModel):
    success: bool
    message: str
    stats: Dict[str, Any]


class SearchResult(BaseModel):
    content: str
    file_path: str
    start_line: int
    end_line: int
    node_type: str
    similarity: float


class SearchResponse(BaseModel):
    success: bool
    query: str
    results: List[SearchResult]
    count: int


class StatsResponse(BaseModel):
    success: bool
    stats: Dict[str, Any]


class ErrorResponse(BaseModel):
    success: bool = False
    error: str
    detail: Optional[str] = None


# API Key validation
def verify_api_key(x_api_key: Optional[str] = Header(None)) -> str:
    """
    Verify OpenAI API key from header or environment.
    API key can be provided via X-API-Key header or OPENAI_API_KEY env var.
    """
    api_key = x_api_key or os.getenv('OPENAI_API_KEY')
    if not api_key:
        raise HTTPException(
            status_code=401,
            detail="API key required. Provide via X-API-Key header or OPENAI_API_KEY environment variable"
        )
    return api_key


def get_db_path(codebase_path: str, custom_db_path: Optional[str] = None) -> str:
    """Generate database path based on codebase path."""
    if custom_db_path:
        return custom_db_path
    # Use a unique db path per codebase
    codebase_name = Path(codebase_path).name
    return f"./data/vector_db_{codebase_name}"


# API Endpoints
@app.get("/", tags=["Health"])
async def root():
    """Health check endpoint."""
    return {
        "service": "Semantic Codebase Indexer API",
        "status": "running",
        "version": "1.0.0",
        "docs": "/docs"
    }


@app.post("/index", response_model=IndexResponse, tags=["Indexing"])
async def index_codebase(
    request: IndexRequest,
    api_key: str = Depends(verify_api_key)
):
    """
    Index a codebase for semantic search.
    
    This endpoint:
    1. Builds a Merkle tree of the codebase
    2. Detects changes since last indexing
    3. Chunks changed files using AST parsing
    4. Generates embeddings for code chunks
    5. Stores embeddings in vector database
    
    Requires OpenAI API key via X-API-Key header or OPENAI_API_KEY env var.
    """
    try:
        # Validate codebase path
        codebase_path = Path(request.codebase_path)
        if not codebase_path.exists():
            raise HTTPException(status_code=404, detail=f"Codebase path not found: {request.codebase_path}")
        
        if not codebase_path.is_dir():
            raise HTTPException(status_code=400, detail=f"Codebase path must be a directory: {request.codebase_path}")
        
        # Get database path
        db_path = get_db_path(request.codebase_path, request.db_path)
        
        # Initialize indexer with provided API key
        embedding_gen = EmbeddingGenerator(api_key=api_key)
        indexer = CodebaseIndexer(
            codebase_path=str(codebase_path),
            db_path=db_path,
            embedding_generator=embedding_gen,
            max_chunk_tokens=request.max_chunk_tokens
        )
        
        # Index the codebase
        stats = indexer.index_codebase(force_reindex=request.force_reindex)
        
        return IndexResponse(
            success=True,
            message="Indexing completed successfully",
            stats=stats
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Indexing failed: {str(e)}")


@app.post("/search", response_model=SearchResponse, tags=["Search"])
async def search_codebase(
    request: SearchRequest,
    api_key: str = Depends(verify_api_key)
):
    """
    Search a codebase using semantic similarity.
    
    Generates an embedding for the query and finds the most similar code chunks
    in the vector database. Returns code snippets with file paths and line numbers.
    
    Requires OpenAI API key via X-API-Key header or OPENAI_API_KEY env var.
    """
    try:
        # Validate codebase path
        codebase_path = Path(request.codebase_path)
        if not codebase_path.exists():
            raise HTTPException(status_code=404, detail=f"Codebase path not found: {request.codebase_path}")
        
        # Get database path
        db_path = get_db_path(request.codebase_path, request.db_path)
        
        # Initialize indexer with provided API key
        embedding_gen = EmbeddingGenerator(api_key=api_key)
        indexer = CodebaseIndexer(
            codebase_path=str(codebase_path),
            db_path=db_path,
            embedding_generator=embedding_gen
        )
        
        # Perform search
        results = indexer.search(
            query=request.query,
            n_results=request.n_results,
            file_filter=request.file_filter
        )
        
        # Format results
        formatted_results = [
            SearchResult(
                content=r['content'],
                file_path=r['metadata']['file_path'],
                start_line=r['metadata']['start_line'],
                end_line=r['metadata']['end_line'],
                node_type=r['metadata']['node_type'],
                similarity=1.0 - r['distance'] if r.get('distance') else 0.0
            )
            for r in results
        ]
        
        return SearchResponse(
            success=True,
            query=request.query,
            results=formatted_results,
            count=len(formatted_results)
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Search failed: {str(e)}")


@app.post("/stats", response_model=StatsResponse, tags=["Management"])
async def get_stats(request: StatsRequest):
    """
    Get statistics about an indexed codebase.
    
    Returns information about the number of indexed chunks, files, and database size.
    Does not require API key as it only reads existing data.
    """
    try:
        # Validate codebase path
        codebase_path = Path(request.codebase_path)
        if not codebase_path.exists():
            raise HTTPException(status_code=404, detail=f"Codebase path not found: {request.codebase_path}")
        
        # Get database path
        db_path = get_db_path(request.codebase_path, request.db_path)
        
        # Initialize indexer (no API key needed for stats)
        indexer = CodebaseIndexer(
            codebase_path=str(codebase_path),
            db_path=db_path
        )
        
        # Get stats
        stats = indexer.get_stats()
        
        return StatsResponse(
            success=True,
            stats=stats
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get stats: {str(e)}")


@app.post("/clear", tags=["Management"])
async def clear_index(request: ClearRequest):
    """
    Clear the index for a codebase.
    
    Removes all embeddings and cached data for the specified codebase.
    Does not require API key as it only deletes local data.
    """
    try:
        # Validate codebase path
        codebase_path = Path(request.codebase_path)
        if not codebase_path.exists():
            raise HTTPException(status_code=404, detail=f"Codebase path not found: {request.codebase_path}")
        
        # Get database path
        db_path = get_db_path(request.codebase_path, request.db_path)
        
        # Initialize indexer (no API key needed for clearing)
        indexer = CodebaseIndexer(
            codebase_path=str(codebase_path),
            db_path=db_path
        )
        
        # Clear the index
        indexer.clear_index()
        
        return {
            "success": True,
            "message": f"Index cleared for {request.codebase_path}"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to clear index: {str(e)}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
