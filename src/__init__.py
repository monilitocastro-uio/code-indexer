"""Codebase indexer package."""
from .indexer import CodebaseIndexer
from .chunker import CodeChunker, CodeChunk
from .embeddings import EmbeddingGenerator
from .vector_db import VectorDatabase
from .merkle_tree import MerkleTree

__version__ = "0.1.0"
__all__ = [
    'CodebaseIndexer',
    'CodeChunker',
    'CodeChunk',
    'EmbeddingGenerator',
    'VectorDatabase',
    'MerkleTree'
]
