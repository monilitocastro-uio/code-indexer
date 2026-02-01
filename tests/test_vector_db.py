"""
Unit tests for the vector database.
"""
import tempfile
import shutil
from pathlib import Path
import pytest

from src.vector_db import VectorDatabase
from src.chunker import CodeChunk


class TestVectorDatabase:
    """Test cases for VectorDatabase class."""
    
    @pytest.fixture
    def temp_db_path(self):
        """Create a temporary directory for database."""
        temp = tempfile.mkdtemp()
        yield temp
        shutil.rmtree(temp)
    
    @pytest.fixture
    def sample_chunks(self):
        """Create sample code chunks for testing."""
        return [
            CodeChunk(
                content="def hello():\n    print('hello')",
                start_line=1,
                end_line=2,
                file_path="test.py",
                node_type="function_definition",
                chunk_hash="abc123"
            ),
            CodeChunk(
                content="class MyClass:\n    pass",
                start_line=4,
                end_line=5,
                file_path="test.py",
                node_type="class_definition",
                chunk_hash="def456"
            )
        ]
    
    @pytest.fixture
    def sample_embeddings(self):
        """Create sample embeddings (384-dimensional for testing)."""
        import random
        random.seed(42)
        return [
            [random.random() for _ in range(384)],
            [random.random() for _ in range(384)]
        ]
    
    def test_database_initialization(self, temp_db_path):
        """Test database can be initialized."""
        db = VectorDatabase(db_path=temp_db_path)
        assert db is not None
        assert db.collection is not None
    
    def test_add_chunks(self, temp_db_path, sample_chunks, sample_embeddings):
        """Test adding chunks to database."""
        db = VectorDatabase(db_path=temp_db_path)
        
        db.add_chunks(sample_chunks, sample_embeddings)
        
        stats = db.get_stats()
        assert stats['total_chunks'] == 2
    
    def test_add_chunks_mismatch_error(self, temp_db_path, sample_chunks):
        """Test error when chunks and embeddings don't match."""
        db = VectorDatabase(db_path=temp_db_path)
        
        # Provide wrong number of embeddings
        with pytest.raises(ValueError):
            db.add_chunks(sample_chunks, [[0.1] * 384])  # Only 1 embedding for 2 chunks
    
    def test_search(self, temp_db_path, sample_chunks, sample_embeddings):
        """Test searching for similar chunks."""
        db = VectorDatabase(db_path=temp_db_path)
        db.add_chunks(sample_chunks, sample_embeddings)
        
        # Search with the same embedding as first chunk
        results = db.search(sample_embeddings[0], n_results=1)
        
        assert len(results) > 0
        assert 'content' in results[0]
        assert 'metadata' in results[0]
    
    def test_search_with_file_filter(self, temp_db_path, sample_embeddings):
        """Test searching with file path filter."""
        # Create chunks from different files
        chunks = [
            CodeChunk("code1", 1, 2, "file1.py", "function", "hash1"),
            CodeChunk("code2", 1, 2, "file2.py", "function", "hash2")
        ]
        
        db = VectorDatabase(db_path=temp_db_path)
        db.add_chunks(chunks, sample_embeddings)
        
        # Search with filter
        results = db.search(sample_embeddings[0], n_results=10, file_path_filter="file1.py")
        
        # Should only return results from file1.py
        for result in results:
            assert result['metadata']['file_path'] == "file1.py"
    
    def test_delete_by_file_path(self, temp_db_path, sample_chunks, sample_embeddings):
        """Test deleting chunks by file path."""
        db = VectorDatabase(db_path=temp_db_path)
        db.add_chunks(sample_chunks, sample_embeddings)
        
        # Verify chunks were added
        assert db.get_stats()['total_chunks'] == 2
        
        # Delete chunks from test.py
        db.delete_by_file_path("test.py")
        
        # Should have no chunks now
        assert db.get_stats()['total_chunks'] == 0
    
    def test_delete_by_multiple_file_paths(self, temp_db_path, sample_embeddings):
        """Test deleting chunks from multiple files."""
        chunks = [
            CodeChunk("code1", 1, 2, "file1.py", "function", "hash1"),
            CodeChunk("code2", 1, 2, "file2.py", "function", "hash2"),
            CodeChunk("code3", 1, 2, "file3.py", "function", "hash3")
        ]
        
        embeddings = sample_embeddings + [sample_embeddings[0]]
        
        db = VectorDatabase(db_path=temp_db_path)
        db.add_chunks(chunks, embeddings)
        
        # Delete two files
        db.delete_by_file_paths(["file1.py", "file2.py"])
        
        # Should only have file3.py left
        assert db.get_stats()['total_chunks'] == 1
    
    def test_get_stats(self, temp_db_path, sample_chunks, sample_embeddings):
        """Test getting database statistics."""
        db = VectorDatabase(db_path=temp_db_path)
        db.add_chunks(sample_chunks, sample_embeddings)
        
        stats = db.get_stats()
        
        assert 'total_chunks' in stats
        assert 'total_files' in stats
        assert 'collection_name' in stats
        assert 'db_path' in stats
        assert stats['total_chunks'] == 2
        assert stats['total_files'] == 1  # Both chunks from same file
    
    def test_clear(self, temp_db_path, sample_chunks, sample_embeddings):
        """Test clearing the database."""
        db = VectorDatabase(db_path=temp_db_path)
        db.add_chunks(sample_chunks, sample_embeddings)
        
        assert db.get_stats()['total_chunks'] == 2
        
        db.clear()
        
        assert db.get_stats()['total_chunks'] == 0
    
    def test_upsert_behavior(self, temp_db_path, sample_chunks, sample_embeddings):
        """Test that adding same chunk twice updates it (upsert)."""
        db = VectorDatabase(db_path=temp_db_path)
        
        # Add chunks
        db.add_chunks(sample_chunks, sample_embeddings)
        initial_count = db.get_stats()['total_chunks']
        
        # Add same chunks again
        db.add_chunks(sample_chunks, sample_embeddings)
        final_count = db.get_stats()['total_chunks']
        
        # Count should be same (upsert, not duplicate)
        assert initial_count == final_count
    
    def test_skip_empty_embeddings(self, temp_db_path, sample_chunks):
        """Test that chunks with empty embeddings are skipped."""
        db = VectorDatabase(db_path=temp_db_path)
        
        # One valid, one empty embedding
        embeddings = [[0.1] * 384, []]
        
        db.add_chunks(sample_chunks, embeddings)
        
        # Should only add the chunk with valid embedding
        assert db.get_stats()['total_chunks'] == 1
    
    def test_persistent_storage(self, temp_db_path, sample_chunks, sample_embeddings):
        """Test that data persists across database instances."""
        # Add data with first instance
        db1 = VectorDatabase(db_path=temp_db_path)
        db1.add_chunks(sample_chunks, sample_embeddings)
        count1 = db1.get_stats()['total_chunks']
        
        # Create new instance pointing to same path
        db2 = VectorDatabase(db_path=temp_db_path)
        count2 = db2.get_stats()['total_chunks']
        
        # Data should persist
        assert count1 == count2 == 2


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
