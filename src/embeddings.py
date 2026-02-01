"""
Embedding generator for code chunks.
Uses OpenAI's embedding API or other embedding models.
"""
import os
from typing import List, Optional
from openai import OpenAI
from dotenv import load_dotenv
from .chunker import CodeChunk


load_dotenv()


class EmbeddingGenerator:
    """
    Generates embeddings for code chunks using OpenAI's API.
    """
    
    def __init__(
        self, 
        model: str = "text-embedding-3-small",
        api_key: Optional[str] = None
    ):
        """
        Initialize the embedding generator.
        
        Args:
            model: OpenAI embedding model to use
            api_key: OpenAI API key (defaults to OPENAI_API_KEY env var)
        """
        self.model = model
        self.api_key = api_key or os.getenv('OPENAI_API_KEY')
        
        if not self.api_key:
            raise ValueError(
                "OpenAI API key must be provided or set in OPENAI_API_KEY environment variable"
            )
        
        self.client = OpenAI(api_key=self.api_key)

    def generate_embedding(self, text: str) -> List[float]:
        """
        Generate embedding for a single text.
        
        Args:
            text: Text to embed
            
        Returns:
            List of floats representing the embedding vector
        """
        try:
            response = self.client.embeddings.create(
                input=text,
                model=self.model
            )
            return response.data[0].embedding
        except Exception as e:
            print(f"Error generating embedding: {e}")
            return []

    def generate_embeddings_batch(
        self, 
        texts: List[str],
        batch_size: int = 100
    ) -> List[List[float]]:
        """
        Generate embeddings for multiple texts in batches.
        
        Args:
            texts: List of texts to embed
            batch_size: Number of texts to process in each batch
            
        Returns:
            List of embedding vectors
        """
        all_embeddings = []
        
        for i in range(0, len(texts), batch_size):
            batch = texts[i:i + batch_size]
            
            try:
                response = self.client.embeddings.create(
                    input=batch,
                    model=self.model
                )
                
                # Extract embeddings in order
                batch_embeddings = [item.embedding for item in response.data]
                all_embeddings.extend(batch_embeddings)
                
            except Exception as e:
                print(f"Error generating embeddings for batch {i//batch_size}: {e}")
                # Add empty embeddings for failed batch
                all_embeddings.extend([[] for _ in batch])
        
        return all_embeddings

    def generate_chunk_embeddings(
        self, 
        chunks: List[CodeChunk],
        add_metadata: bool = True
    ) -> List[List[float]]:
        """
        Generate embeddings for code chunks.
        
        Args:
            chunks: List of CodeChunk objects
            add_metadata: Whether to prepend metadata to chunk content
            
        Returns:
            List of embedding vectors
        """
        texts = []
        
        for chunk in chunks:
            text = chunk.content
            
            # Optionally add metadata to help with context
            if add_metadata:
                metadata = f"# File: {chunk.file_path}\n"
                metadata += f"# Lines: {chunk.start_line}-{chunk.end_line}\n"
                metadata += f"# Type: {chunk.node_type}\n\n"
                text = metadata + text
            
            texts.append(text)
        
        return self.generate_embeddings_batch(texts)


class LocalEmbeddingGenerator:
    """
    Alternative embedding generator using local models.
    Useful for privacy or when you don't want to use OpenAI.
    """
    
    def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
        """
        Initialize with a local sentence transformer model.
        Requires: pip install sentence-transformers
        """
        try:
            from sentence_transformers import SentenceTransformer
            self.model = SentenceTransformer(model_name)
        except ImportError:
            raise ImportError(
                "sentence-transformers not installed. "
                "Install with: pip install sentence-transformers"
            )

    def generate_embedding(self, text: str) -> List[float]:
        """Generate embedding for a single text."""
        embedding = self.model.encode(text, convert_to_numpy=True)
        return embedding.tolist()

    def generate_embeddings_batch(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings for multiple texts."""
        embeddings = self.model.encode(texts, convert_to_numpy=True)
        return embeddings.tolist()

    def generate_chunk_embeddings(
        self, 
        chunks: List[CodeChunk],
        add_metadata: bool = True
    ) -> List[List[float]]:
        """Generate embeddings for code chunks."""
        texts = []
        
        for chunk in chunks:
            text = chunk.content
            
            if add_metadata:
                metadata = f"# File: {chunk.file_path}\n"
                metadata += f"# Lines: {chunk.start_line}-{chunk.end_line}\n"
                metadata += f"# Type: {chunk.node_type}\n\n"
                text = metadata + text
            
            texts.append(text)
        
        return self.generate_embeddings_batch(texts)
