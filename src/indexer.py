"""
Main indexer orchestrating the indexing pipeline.
Combines Merkle trees, code chunking, and embeddings.
"""
import json
from pathlib import Path
from typing import Optional, List, Dict, Set
from tqdm import tqdm

from .merkle_tree import MerkleTree
from .chunker import CodeChunker, CodeChunk
from .embeddings import EmbeddingGenerator
from .vector_db import VectorDatabase


class CodebaseIndexer:
    """
    Main indexer that orchestrates the entire indexing pipeline.
    """
    
    def __init__(
        self,
        codebase_path: str,
        db_path: str = "./data/vector_db",
        merkle_cache_path: str = "./data/merkle_tree.json",
        embedding_generator: Optional[EmbeddingGenerator] = None,
        max_chunk_tokens: int = 1000
    ):
        """
        Initialize the codebase indexer.
        
        Args:
            codebase_path: Path to the codebase to index
            db_path: Path to store the vector database
            merkle_cache_path: Path to cache the Merkle tree
            embedding_generator: Custom embedding generator (optional)
            max_chunk_tokens: Maximum tokens per chunk
        """
        self.codebase_path = Path(codebase_path)
        self.db_path = db_path
        self.merkle_cache_path = Path(merkle_cache_path)
        
        # Initialize components
        self.chunker = CodeChunker(max_chunk_tokens=max_chunk_tokens)
        self.vector_db = VectorDatabase(db_path=db_path)
        self._embedding_generator = embedding_generator  # Lazy-load if None
        
        # Create cache directory
        self.merkle_cache_path.parent.mkdir(parents=True, exist_ok=True)

    @property
    def embedding_generator(self):
        """Lazy-load embedding generator to avoid requiring API key for stats/clear operations."""
        if self._embedding_generator is None:
            self._embedding_generator = EmbeddingGenerator()
        return self._embedding_generator

    def index_codebase(self, force_reindex: bool = False) -> Dict[str, any]:
        """
        Index the entire codebase.
        
        Args:
            force_reindex: If True, reindex everything regardless of changes
            
        Returns:
            Dictionary with indexing statistics
        """
        print(f"Indexing codebase: {self.codebase_path}")
        
        # Build new Merkle tree
        print("Building Merkle tree...")
        new_tree = MerkleTree(self.codebase_path)
        new_tree.build_tree()
        
        # Check for changes if cache exists and not forcing reindex
        files_to_index = set()
        
        if self.merkle_cache_path.exists() and not force_reindex:
            print("Checking for changes...")
            old_tree = MerkleTree.load(self.merkle_cache_path)
            changes = new_tree.compare_trees(old_tree)
            
            # Collect all files that need reindexing
            files_to_index = changes['added'] | changes['modified']
            
            # Delete old chunks for modified/deleted files
            deleted_and_modified = changes['deleted'] | changes['modified']
            if deleted_and_modified:
                print(f"Removing {len(deleted_and_modified)} outdated files from index...")
                full_paths = [str(self.codebase_path / fp) for fp in deleted_and_modified]
                self.vector_db.delete_by_file_paths(full_paths)
            
            print(f"Changes detected: {len(changes['added'])} added, "
                  f"{len(changes['modified'])} modified, {len(changes['deleted'])} deleted")
        else:
            # Index everything
            print("No cache found or force reindex - indexing all files...")
            files_to_index = set(new_tree.get_all_files())
        
        if not files_to_index:
            print("No changes detected. Index is up to date.")
            new_tree.save(self.merkle_cache_path)
            return self._get_stats()
        
        # Convert relative paths to absolute
        files_to_index_abs = [str(self.codebase_path / fp) for fp in files_to_index]
        
        # Index files
        stats = self._index_files(files_to_index_abs)
        
        # Save Merkle tree
        print("Saving Merkle tree cache...")
        new_tree.save(self.merkle_cache_path)
        
        print("Indexing complete!")
        return stats

    def _index_files(self, file_paths: List[str]) -> Dict[str, any]:
        """
        Index a list of files.
        
        Args:
            file_paths: List of absolute file paths to index
            
        Returns:
            Dictionary with indexing statistics
        """
        # Filter for supported files
        supported_files = [
            fp for fp in file_paths 
            if self.chunker.get_language(fp) or Path(fp).suffix in ['.txt', '.md']
        ]
        
        if not supported_files:
            print("No supported files to index.")
            return self._get_stats()
        
        print(f"Processing {len(supported_files)} files...")
        
        all_chunks = []
        
        # Chunk all files
        for file_path in tqdm(supported_files, desc="Chunking files"):
            try:
                chunks = self.chunker.chunk_file(file_path)
                all_chunks.extend(chunks)
            except Exception as e:
                print(f"Error chunking {file_path}: {e}")
        
        if not all_chunks:
            print("No chunks generated.")
            return self._get_stats()
        
        print(f"Generated {len(all_chunks)} chunks")
        
        # Generate embeddings
        print("Generating embeddings...")
        embeddings = self.embedding_generator.generate_chunk_embeddings(
            all_chunks,
            add_metadata=True
        )
        
        # Add to vector database
        print("Adding to vector database...")
        self.vector_db.add_chunks(all_chunks, embeddings)
        
        return self._get_stats()

    def search(
        self,
        query: str,
        n_results: int = 10,
        file_filter: Optional[str] = None
    ) -> List[Dict]:
        """
        Search the codebase for relevant code chunks.
        
        Args:
            query: Search query
            n_results: Number of results to return
            file_filter: Optional file path filter
            
        Returns:
            List of search results
        """
        results = self.vector_db.search_by_text(
            query_text=query,
            embedding_generator=self.embedding_generator,
            n_results=n_results,
            file_path_filter=file_filter
        )
        
        return results

    def _get_stats(self) -> Dict[str, any]:
        """Get indexing statistics."""
        db_stats = self.vector_db.get_stats()
        
        return {
            'codebase_path': str(self.codebase_path),
            'total_chunks': db_stats['total_chunks'],
            'total_files': db_stats['total_files'],
            'db_path': db_stats['db_path']
        }

    def get_stats(self) -> Dict[str, any]:
        """Get current indexing statistics."""
        return self._get_stats()

    def clear_index(self) -> None:
        """Clear the entire index."""
        print("Clearing index...")
        self.vector_db.clear()
        
        if self.merkle_cache_path.exists():
            self.merkle_cache_path.unlink()
        
        print("Index cleared.")
