"""
Vector database integration using ChromaDB.
Stores and retrieves code chunk embeddings for semantic search.
"""
import os
from pathlib import Path
from typing import List, Dict, Optional, Any
import chromadb
from chromadb.config import Settings
from .chunker import CodeChunk


class VectorDatabase:
    """
    Vector database wrapper for storing and querying code embeddings.
    Uses ChromaDB as the backend.
    """
    
    def __init__(
        self, 
        db_path: str = "./data/vector_db",
        collection_name: str = "codebase"
    ):
        """
        Initialize the vector database.
        
        Args:
            db_path: Path to store the database
            collection_name: Name of the collection to use
        """
        self.db_path = Path(db_path)
        self.collection_name = collection_name
        
        # Create directory if it doesn't exist
        self.db_path.mkdir(parents=True, exist_ok=True)
        
        # Initialize ChromaDB client
        self.client = chromadb.PersistentClient(
            path=str(self.db_path),
            settings=Settings(
                anonymized_telemetry=False,
                allow_reset=True
            )
        )
        
        # Get or create collection
        self.collection = self.client.get_or_create_collection(
            name=collection_name,
            metadata={"description": "Code chunk embeddings"}
        )

    def add_chunks(
        self, 
        chunks: List[CodeChunk], 
        embeddings: List[List[float]]
    ) -> None:
        """
        Add code chunks with their embeddings to the database.
        
        Args:
            chunks: List of CodeChunk objects
            embeddings: List of embedding vectors
        """
        if len(chunks) != len(embeddings):
            raise ValueError("Number of chunks must match number of embeddings")
        
        # Prepare data for ChromaDB
        ids = []
        documents = []
        metadatas = []
        embeddings_list = []
        
        for i, (chunk, embedding) in enumerate(zip(chunks, embeddings)):
            if not embedding:  # Skip chunks with failed embeddings
                continue
            
            # Use chunk hash + file path as ID
            chunk_id = f"{chunk.chunk_hash}_{chunk.file_path}_{chunk.start_line}"
            
            ids.append(chunk_id)
            documents.append(chunk.content)
            
            metadatas.append({
                'file_path': chunk.file_path,
                'start_line': chunk.start_line,
                'end_line': chunk.end_line,
                'node_type': chunk.node_type,
                'chunk_hash': chunk.chunk_hash
            })
            
            embeddings_list.append(embedding)
        
        if ids:
            # Add to collection (upsert to handle duplicates)
            self.collection.upsert(
                ids=ids,
                embeddings=embeddings_list,
                documents=documents,
                metadatas=metadatas
            )

    def search(
        self, 
        query_embedding: List[float],
        n_results: int = 10,
        file_path_filter: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Search for similar code chunks.
        
        Args:
            query_embedding: Query embedding vector
            n_results: Number of results to return
            file_path_filter: Optional file path to filter results
            
        Returns:
            List of result dictionaries with content, metadata, and distance
        """
        # Build where clause for filtering
        where = None
        if file_path_filter:
            where = {"file_path": {"$eq": file_path_filter}}
        
        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=n_results,
            where=where
        )
        
        # Format results
        formatted_results = []
        
        if results['ids'] and results['ids'][0]:
            for i in range(len(results['ids'][0])):
                formatted_results.append({
                    'id': results['ids'][0][i],
                    'content': results['documents'][0][i],
                    'metadata': results['metadatas'][0][i],
                    'distance': results['distances'][0][i] if 'distances' in results else None
                })
        
        return formatted_results

    def search_by_text(
        self,
        query_text: str,
        embedding_generator,
        n_results: int = 10,
        file_path_filter: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Search using text query (generates embedding first).
        
        Args:
            query_text: Text query
            embedding_generator: EmbeddingGenerator instance
            n_results: Number of results to return
            file_path_filter: Optional file path filter
            
        Returns:
            List of search results
        """
        # Generate embedding for query
        query_embedding = embedding_generator.generate_embedding(query_text)
        
        if not query_embedding:
            return []
        
        return self.search(
            query_embedding=query_embedding,
            n_results=n_results,
            file_path_filter=file_path_filter
        )

    def delete_by_file_path(self, file_path: str) -> None:
        """
        Delete all chunks from a specific file.
        
        Args:
            file_path: File path to delete
        """
        # Get all IDs for this file
        results = self.collection.get(
            where={"file_path": {"$eq": file_path}}
        )
        
        if results['ids']:
            self.collection.delete(ids=results['ids'])

    def delete_by_file_paths(self, file_paths: List[str]) -> None:
        """
        Delete chunks from multiple files.
        
        Args:
            file_paths: List of file paths to delete
        """
        for file_path in file_paths:
            self.delete_by_file_path(file_path)

    def get_stats(self) -> Dict[str, Any]:
        """
        Get statistics about the vector database.
        
        Returns:
            Dictionary with database statistics
        """
        count = self.collection.count()
        
        # Get unique file paths
        all_items = self.collection.get()
        unique_files = set()
        
        if all_items['metadatas']:
            for metadata in all_items['metadatas']:
                unique_files.add(metadata.get('file_path', ''))
        
        return {
            'total_chunks': count,
            'total_files': len(unique_files),
            'collection_name': self.collection_name,
            'db_path': str(self.db_path)
        }

    def clear(self) -> None:
        """Clear all data from the collection."""
        self.client.delete_collection(name=self.collection_name)
        self.collection = self.client.create_collection(
            name=self.collection_name,
            metadata={"description": "Code chunk embeddings"}
        )

    def reset_database(self) -> None:
        """Completely reset the database (delete everything)."""
        self.client.reset()
        self.collection = self.client.create_collection(
            name=self.collection_name,
            metadata={"description": "Code chunk embeddings"}
        )
