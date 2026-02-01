"""
Unit tests for the Merkle tree implementation.
"""
import tempfile
import shutil
from pathlib import Path
import pytest

from src.merkle_tree import MerkleTree, MerkleNode


class TestMerkleTree:
    """Test cases for MerkleTree class."""
    
    @pytest.fixture
    def temp_dir(self):
        """Create a temporary directory for testing."""
        temp = tempfile.mkdtemp()
        yield Path(temp)
        shutil.rmtree(temp)
    
    def test_build_tree_single_file(self, temp_dir):
        """Test building a tree with a single file."""
        # Create a test file
        test_file = temp_dir / "test.py"
        test_file.write_text("print('hello')")
        
        # Build tree
        tree = MerkleTree(temp_dir)
        root = tree.build_tree()
        
        assert root is not None
        assert root.hash is not None
        assert not root.is_file
    
    def test_build_tree_multiple_files(self, temp_dir):
        """Test building a tree with multiple files."""
        # Create test files
        (temp_dir / "file1.py").write_text("import os")
        (temp_dir / "file2.py").write_text("import sys")
        
        # Build tree
        tree = MerkleTree(temp_dir)
        root = tree.build_tree()
        
        assert root is not None
        files = tree.get_all_files()
        assert len(files) == 2
    
    def test_compare_trees_no_changes(self, temp_dir):
        """Test comparing identical trees."""
        # Create files
        (temp_dir / "test.py").write_text("print('hello')")
        
        # Build two identical trees
        tree1 = MerkleTree(temp_dir)
        tree1.build_tree()
        
        tree2 = MerkleTree(temp_dir)
        tree2.build_tree()
        
        # Compare
        changes = tree1.compare_trees(tree2)
        
        assert len(changes['added']) == 0
        assert len(changes['modified']) == 0
        assert len(changes['deleted']) == 0
    
    def test_compare_trees_with_changes(self, temp_dir):
        """Test comparing trees with changes."""
        # Create initial file
        test_file = temp_dir / "test.py"
        test_file.write_text("print('hello')")
        
        # Build first tree
        tree1 = MerkleTree(temp_dir)
        tree1.build_tree()
        
        # Modify file
        test_file.write_text("print('world')")
        
        # Build second tree
        tree2 = MerkleTree(temp_dir)
        tree2.build_tree()
        
        # Compare
        changes = tree2.compare_trees(tree1)
        
        assert len(changes['modified']) == 1
        assert 'test.py' in changes['modified']
    
    def test_save_and_load(self, temp_dir):
        """Test saving and loading a tree."""
        # Create files
        (temp_dir / "test.py").write_text("import os")
        
        # Build and save tree
        tree1 = MerkleTree(temp_dir)
        tree1.build_tree()
        
        save_path = temp_dir / "tree.json"
        tree1.save(save_path)
        
        # Load tree
        tree2 = MerkleTree.load(save_path)
        
        assert tree1.get_root_hash() == tree2.get_root_hash()
    
    def test_ignore_patterns(self, temp_dir):
        """Test that ignore patterns work."""
        # Create files (some should be ignored)
        (temp_dir / "test.py").write_text("import os")
        (temp_dir / "test.pyc").write_text("compiled")
        (temp_dir / "__pycache__").mkdir()
        (temp_dir / "__pycache__" / "cached.pyc").write_text("cached")
        (temp_dir / ".env").write_text("SECRET=123")
        
        # Build tree
        tree = MerkleTree(temp_dir)
        tree.build_tree()
        
        files = tree.get_all_files()
        
        # Should only include .py file
        assert len(files) == 1
        assert files[0] == "test.py"
    
    def test_build_tree_nested_directories(self, temp_dir):
        """Test building tree with nested directory structure."""
        # Create nested structure
        (temp_dir / "src").mkdir()
        (temp_dir / "src" / "utils").mkdir()
        (temp_dir / "src" / "main.py").write_text("# main")
        (temp_dir / "src" / "utils" / "helper.py").write_text("# helper")
        (temp_dir / "tests").mkdir()
        (temp_dir / "tests" / "test_main.py").write_text("# test")
        
        tree = MerkleTree(temp_dir)
        root = tree.build_tree()
        
        files = tree.get_all_files()
        assert len(files) == 3
        assert any("src/main.py" in f or "src\\main.py" in f for f in files)
        assert any("src/utils/helper.py" in f or "src\\utils\\helper.py" in f for f in files)
    
    def test_compare_trees_file_added(self, temp_dir):
        """Test detecting new files."""
        # Create initial file
        (temp_dir / "old.py").write_text("old")
        
        tree1 = MerkleTree(temp_dir)
        tree1.build_tree()
        
        # Add new file
        (temp_dir / "new.py").write_text("new")
        
        tree2 = MerkleTree(temp_dir)
        tree2.build_tree()
        
        changes = tree2.compare_trees(tree1)
        
        assert len(changes['added']) == 1
        assert 'new.py' in changes['added']
        assert len(changes['modified']) == 0
    
    def test_compare_trees_file_deleted(self, temp_dir):
        """Test detecting deleted files."""
        # Create initial files
        (temp_dir / "keep.py").write_text("keep")
        delete_file = temp_dir / "delete.py"
        delete_file.write_text("delete")
        
        tree1 = MerkleTree(temp_dir)
        tree1.build_tree()
        
        # Delete file
        delete_file.unlink()
        
        tree2 = MerkleTree(temp_dir)
        tree2.build_tree()
        
        changes = tree2.compare_trees(tree1)
        
        assert len(changes['deleted']) == 1
        assert 'delete.py' in changes['deleted']
    
    def test_compare_trees_multiple_changes(self, temp_dir):
        """Test detecting multiple types of changes simultaneously."""
        # Initial state
        (temp_dir / "unchanged.py").write_text("unchanged")
        modify_file = temp_dir / "modify.py"
        modify_file.write_text("old content")
        delete_file = temp_dir / "delete.py"
        delete_file.write_text("to delete")
        
        tree1 = MerkleTree(temp_dir)
        tree1.build_tree()
        
        # Make changes
        modify_file.write_text("new content")  # Modified
        delete_file.unlink()  # Deleted
        (temp_dir / "added.py").write_text("new file")  # Added
        
        tree2 = MerkleTree(temp_dir)
        tree2.build_tree()
        
        changes = tree2.compare_trees(tree1)
        
        assert len(changes['added']) == 1
        assert len(changes['modified']) == 1
        assert len(changes['deleted']) == 1
        assert 'added.py' in changes['added']
        assert 'modify.py' in changes['modified']
        assert 'delete.py' in changes['deleted']
    
    def test_hash_determinism(self, temp_dir):
        """Test that same content produces same hash."""
        test_file = temp_dir / "test.py"
        test_file.write_text("same content")
        
        tree1 = MerkleTree(temp_dir)
        tree1.build_tree()
        hash1 = tree1.get_root_hash()
        
        tree2 = MerkleTree(temp_dir)
        tree2.build_tree()
        hash2 = tree2.get_root_hash()
        
        assert hash1 == hash2
    
    def test_custom_ignore_patterns(self, temp_dir):
        """Test custom ignore patterns."""
        (temp_dir / "keep.txt").write_text("keep")
        (temp_dir / "ignore.log").write_text("ignore")
        
        tree = MerkleTree(temp_dir, ignore_patterns=['*.log'])
        tree.build_tree()
        
        files = tree.get_all_files()
        assert len(files) == 1
        assert 'keep.txt' in files[0]
    
    def test_empty_directory(self, temp_dir):
        """Test building tree for empty directory."""
        tree = MerkleTree(temp_dir)
        root = tree.build_tree()
        
        assert root is not None
        assert root.hash is not None
        assert len(tree.get_all_files()) == 0
    
    def test_binary_file_handling(self, temp_dir):
        """Test that binary files are handled correctly."""
        binary_file = temp_dir / "binary.dat"
        binary_file.write_bytes(b'\x00\x01\x02\xFF')
        
        tree = MerkleTree(temp_dir)
        root = tree.build_tree()
        
        assert root is not None
        files = tree.get_all_files()
        assert len(files) == 1
    
    def test_merkle_node_serialization(self):
        """Test MerkleNode to_dict and from_dict."""
        node = MerkleNode(
            path="test/file.py",
            hash="abc123",
            is_file=True
        )
        
        # Serialize
        node_dict = node.to_dict()
        assert node_dict['path'] == "test/file.py"
        assert node_dict['hash'] == "abc123"
        assert node_dict['is_file'] is True
        
        # Deserialize
        restored = MerkleNode.from_dict(node_dict)
        assert restored.path == node.path
        assert restored.hash == node.hash
        assert restored.is_file == node.is_file


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
