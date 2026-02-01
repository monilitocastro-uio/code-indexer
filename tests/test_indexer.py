"""
Unit tests for the main indexer.
"""
import tempfile
import shutil
from pathlib import Path
import pytest
from unittest.mock import Mock, patch

from src.indexer import CodebaseIndexer
from src.embeddings import EmbeddingGenerator


class TestCodebaseIndexer:
    """Test cases for CodebaseIndexer class."""
    
    @pytest.fixture
    def temp_codebase(self):
        """Create a temporary codebase for testing."""
        temp = tempfile.mkdtemp()
        temp_path = Path(temp)
        
        # Create sample codebase
        (temp_path / "main.py").write_text("""
def main():
    print("Hello World")

if __name__ == "__main__":
    main()
""")
        (temp_path / "utils.py").write_text("""
def helper():
    return 42

class Helper:
    def method(self):
        pass
""")
        
        yield temp_path
        shutil.rmtree(temp)
    
    @pytest.fixture
    def temp_db_path(self):
        """Create temporary database path."""
        temp = tempfile.mkdtemp()
        yield temp
        shutil.rmtree(temp)
    
    @pytest.fixture
    def mock_embedder(self):
        """Create a mock embedding generator."""
        embedder = Mock(spec=EmbeddingGenerator)
        # Return fake 384-dim embeddings
        embedder.generate_chunk_embeddings.return_value = [[0.1] * 384]
        return embedder
    
    def test_indexer_initialization(self, temp_codebase, temp_db_path, mock_embedder):
        """Test indexer can be initialized."""
        indexer = CodebaseIndexer(
            codebase_path=str(temp_codebase),
            db_path=temp_db_path,
            embedding_generator=mock_embedder
        )
        assert indexer is not None
        assert indexer.codebase_path == temp_codebase
    
    def test_initial_indexing(self, temp_codebase, temp_db_path, mock_embedder):
        """Test initial indexing of codebase."""
        # Mock the embedder to return proper number of embeddings
        def mock_generate(chunks, add_metadata=True):
            return [[0.1] * 384 for _ in chunks]
        
        mock_embedder.generate_chunk_embeddings.side_effect = mock_generate
        
        indexer = CodebaseIndexer(
            codebase_path=str(temp_codebase),
            db_path=temp_db_path,
            embedding_generator=mock_embedder
        )
        
        stats = indexer.index_codebase()
        
        assert stats['total_chunks'] > 0
        assert stats['total_files'] > 0
        assert mock_embedder.generate_chunk_embeddings.called
    
    def test_incremental_update(self, temp_codebase, temp_db_path, mock_embedder):
        """Test incremental updates only reindex changed files."""
        def mock_generate(chunks, add_metadata=True):
            return [[0.1] * 384 for _ in chunks]
        
        mock_embedder.generate_chunk_embeddings.side_effect = mock_generate
        
        indexer = CodebaseIndexer(
            codebase_path=str(temp_codebase),
            db_path=temp_db_path,
            merkle_cache_path=temp_db_path + "/merkle.json",
            embedding_generator=mock_embedder
        )
        
        # Initial index
        stats1 = indexer.index_codebase()
        call_count_1 = mock_embedder.generate_chunk_embeddings.call_count
        
        # Index again without changes
        stats2 = indexer.index_codebase(force_reindex=False)
        call_count_2 = mock_embedder.generate_chunk_embeddings.call_count
        
        # Should not call embedder again if nothing changed
        assert call_count_2 == call_count_1
    
    def test_force_reindex(self, temp_codebase, temp_db_path, mock_embedder):
        """Test force reindexing."""
        def mock_generate(chunks, add_metadata=True):
            return [[0.1] * 384 for _ in chunks]
        
        mock_embedder.generate_chunk_embeddings.side_effect = mock_generate
        
        indexer = CodebaseIndexer(
            codebase_path=str(temp_codebase),
            db_path=temp_db_path,
            embedding_generator=mock_embedder
        )
        
        # Initial index
        indexer.index_codebase()
        call_count_1 = mock_embedder.generate_chunk_embeddings.call_count
        
        # Force reindex
        indexer.index_codebase(force_reindex=True)
        call_count_2 = mock_embedder.generate_chunk_embeddings.call_count
        
        # Should call embedder again
        assert call_count_2 > call_count_1
    
    def test_get_stats(self, temp_codebase, temp_db_path, mock_embedder):
        """Test getting indexer statistics."""
        def mock_generate(chunks, add_metadata=True):
            return [[0.1] * 384 for _ in chunks]
        
        mock_embedder.generate_chunk_embeddings.side_effect = mock_generate
        
        indexer = CodebaseIndexer(
            codebase_path=str(temp_codebase),
            db_path=temp_db_path,
            embedding_generator=mock_embedder
        )
        
        indexer.index_codebase()
        stats = indexer.get_stats()
        
        assert 'codebase_path' in stats
        assert 'total_chunks' in stats
        assert 'total_files' in stats
        assert 'db_path' in stats
    
    def test_search_functionality(self, temp_codebase, temp_db_path, mock_embedder):
        """Test search functionality."""
        def mock_generate(chunks, add_metadata=True):
            return [[0.1] * 384 for _ in chunks]
        
        mock_embedder.generate_chunk_embeddings.side_effect = mock_generate
        mock_embedder.generate_embedding.return_value = [0.1] * 384
        
        indexer = CodebaseIndexer(
            codebase_path=str(temp_codebase),
            db_path=temp_db_path,
            embedding_generator=mock_embedder
        )
        
        indexer.index_codebase()
        
        # Perform search
        results = indexer.search("print hello", n_results=5)
        
        assert isinstance(results, list)
        assert mock_embedder.generate_embedding.called
    
    def test_clear_index(self, temp_codebase, temp_db_path, mock_embedder):
        """Test clearing the index."""
        def mock_generate(chunks, add_metadata=True):
            return [[0.1] * 384 for _ in chunks]
        
        mock_embedder.generate_chunk_embeddings.side_effect = mock_generate
        
        indexer = CodebaseIndexer(
            codebase_path=str(temp_codebase),
            db_path=temp_db_path,
            merkle_cache_path=temp_db_path + "/merkle.json",
            embedding_generator=mock_embedder
        )
        
        # Index and verify
        indexer.index_codebase()
        assert indexer.get_stats()['total_chunks'] > 0
        
        # Clear
        indexer.clear_index()
        
        # Should be empty
        assert indexer.get_stats()['total_chunks'] == 0
        
        # Merkle cache should be deleted
        assert not Path(temp_db_path + "/merkle.json").exists()
    
    def test_handles_empty_codebase(self, temp_db_path, mock_embedder):
        """Test indexing an empty directory."""
        empty_dir = tempfile.mkdtemp()
        
        try:
            indexer = CodebaseIndexer(
                codebase_path=empty_dir,
                db_path=temp_db_path,
                embedding_generator=mock_embedder
            )
            
            stats = indexer.index_codebase()
            
            # Should handle gracefully
            assert stats['total_chunks'] == 0
            assert stats['total_files'] == 0
        
        finally:
            shutil.rmtree(empty_dir)
    
    def test_detects_file_modifications(self, temp_codebase, temp_db_path, mock_embedder):
        """Test that file modifications are detected."""
        def mock_generate(chunks, add_metadata=True):
            return [[0.1] * 384 for _ in chunks]
        
        mock_embedder.generate_chunk_embeddings.side_effect = mock_generate
        
        indexer = CodebaseIndexer(
            codebase_path=str(temp_codebase),
            db_path=temp_db_path,
            merkle_cache_path=temp_db_path + "/merkle.json",
            embedding_generator=mock_embedder
        )
        
        # Initial index
        indexer.index_codebase()
        initial_calls = mock_embedder.generate_chunk_embeddings.call_count
        
        # Modify a file
        (temp_codebase / "main.py").write_text("""
def main():
    print("Modified!")
""")
        
        # Reindex
        indexer.index_codebase(force_reindex=False)
        final_calls = mock_embedder.generate_chunk_embeddings.call_count
        
        # Should have called embedder again for modified file
        assert final_calls > initial_calls


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
