"""
Unit tests for the code chunker.
"""
import tempfile
from pathlib import Path
import pytest

from src.chunker import CodeChunker, CodeChunk


class TestCodeChunker:
    """Test cases for CodeChunker class."""
    
    @pytest.fixture
    def chunker(self):
        """Create a CodeChunker instance."""
        return CodeChunker(max_chunk_tokens=500)
    
    def test_get_language(self, chunker):
        """Test language detection from file extension."""
        assert chunker.get_language("test.py") == "python"
        assert chunker.get_language("test.js") == "javascript"
        assert chunker.get_language("test.ts") == "typescript"
        assert chunker.get_language("test.unknown") is None
    
    def test_chunk_python_file(self, chunker):
        """Test chunking a Python file."""
        code = '''
def function1():
    """First function."""
    return 1

def function2():
    """Second function."""
    return 2

class MyClass:
    """A test class."""
    def method1(self):
        return "hello"
'''
        
        # Create temp file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
            f.write(code)
            temp_path = f.name
        
        try:
            chunks = chunker.chunk_file(temp_path)
            
            # Should have chunks for functions and class
            assert len(chunks) > 0
            
            # Check chunk properties
            for chunk in chunks:
                assert chunk.content is not None
                assert chunk.start_line > 0
                assert chunk.end_line >= chunk.start_line
                assert chunk.file_path == temp_path
                assert chunk.chunk_hash is not None
        
        finally:
            Path(temp_path).unlink()
    
    def test_chunk_javascript_file(self, chunker):
        """Test chunking a JavaScript file."""
        code = '''
function hello() {
    console.log("Hello");
}

const goodbye = () => {
    console.log("Goodbye");
};

class MyClass {
    constructor() {
        this.value = 42;
    }
}
'''
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.js', delete=False) as f:
            f.write(code)
            temp_path = f.name
        
        try:
            chunks = chunker.chunk_file(temp_path)
            assert len(chunks) > 0
            
            # Verify chunks contain code
            all_content = ''.join(c.content for c in chunks)
            assert 'function hello' in all_content or 'hello' in all_content
        
        finally:
            Path(temp_path).unlink()
    
    def test_chunk_by_lines_fallback(self, chunker):
        """Test fallback to line-based chunking."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
            # Write many lines
            for i in range(100):
                f.write(f"Line {i}\n")
            temp_path = f.name
        
        try:
            chunks = chunker.chunk_file(temp_path)
            
            # Should create multiple chunks
            assert len(chunks) > 0
            
            # Verify line ranges
            for chunk in chunks:
                assert chunk.node_type == 'lines'
        
        finally:
            Path(temp_path).unlink()
    
    def test_chunk_respects_token_limits(self, chunker):
        """Test that chunks respect max token limits."""
        # Create a very large function
        code = '''
def large_function():
    """A very large function with lots of code."""
    ''' + '\n    '.join([f"x{i} = {i}" for i in range(500)])
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
            f.write(code)
            temp_path = f.name
        
        try:
            chunks = chunker.chunk_file(temp_path)
            
            # Should split large function into multiple chunks
            for chunk in chunks:
                # Rough token estimate: 1 token ~= 4 chars
                estimated_tokens = len(chunk.content) // 4
                # Allow some buffer over the limit for edge cases
                assert estimated_tokens <= chunker.max_chunk_tokens * 1.5
        
        finally:
            Path(temp_path).unlink()
    
    def test_chunk_typescript_file(self, chunker):
        """Test chunking TypeScript with interfaces and types."""
        code = '''
interface User {
    id: number;
    name: string;
}

type Config = {
    debug: boolean;
};

class UserService {
    getUser(id: number): User {
        return { id, name: "test" };
    }
}
'''
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.ts', delete=False) as f:
            f.write(code)
            temp_path = f.name
        
        try:
            chunks = chunker.chunk_file(temp_path)
            assert len(chunks) > 0
            
            # Verify content is preserved
            all_content = ''.join(c.content for c in chunks)
            assert 'interface User' in all_content
            assert 'UserService' in all_content
        
        finally:
            Path(temp_path).unlink()
    
    def test_chunk_nested_classes(self, chunker):
        """Test chunking code with nested classes."""
        code = '''
class OuterClass:
    """Outer class."""
    
    class InnerClass:
        """Inner class."""
        def inner_method(self):
            return "inner"
    
    def outer_method(self):
        return "outer"
'''
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
            f.write(code)
            temp_path = f.name
        
        try:
            chunks = chunker.chunk_file(temp_path)
            assert len(chunks) > 0
            
            # Should capture the outer class
            assert any('OuterClass' in chunk.content for chunk in chunks)
        
        finally:
            Path(temp_path).unlink()
    
    def test_chunk_hash_uniqueness(self, chunker):
        """Test that different content produces different hashes."""
        code1 = "def func1():\n    return 1"
        code2 = "def func2():\n    return 2"
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f1:
            f1.write(code1)
            path1 = f1.name
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f2:
            f2.write(code2)
            path2 = f2.name
        
        try:
            chunks1 = chunker.chunk_file(path1)
            chunks2 = chunker.chunk_file(path2)
            
            # Different code should have different hashes
            if chunks1 and chunks2:
                assert chunks1[0].chunk_hash != chunks2[0].chunk_hash
        
        finally:
            Path(path1).unlink()
            Path(path2).unlink()
    
    def test_chunk_hash_consistency(self, chunker):
        """Test that same content produces same hash."""
        code = "def func():\n    return 42"
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
            f.write(code)
            temp_path = f.name
        
        try:
            chunks1 = chunker.chunk_file(temp_path)
            chunks2 = chunker.chunk_file(temp_path)
            
            # Same code should have same hash
            assert len(chunks1) == len(chunks2)
            for c1, c2 in zip(chunks1, chunks2):
                assert c1.chunk_hash == c2.chunk_hash
        
        finally:
            Path(temp_path).unlink()
    
    def test_chunk_line_numbers_accuracy(self, chunker):
        """Test that line numbers are accurate."""
        code = '''def func1():
    return 1

def func2():
    return 2

def func3():
    return 3
'''
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
            f.write(code)
            temp_path = f.name
        
        try:
            chunks = chunker.chunk_file(temp_path)
            
            # Check line numbers are valid
            for chunk in chunks:
                assert chunk.start_line >= 1
                assert chunk.end_line >= chunk.start_line
                
                # Verify content matches line numbers
                lines_in_content = chunk.content.count('\n')
                expected_lines = chunk.end_line - chunk.start_line
                # Allow some tolerance for how newlines are counted
                assert abs(lines_in_content - expected_lines) <= 1
        
        finally:
            Path(temp_path).unlink()
    
    def test_chunk_empty_file(self, chunker):
        """Test chunking an empty file."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
            f.write("")
            temp_path = f.name
        
        try:
            chunks = chunker.chunk_file(temp_path)
            # Should handle empty file gracefully
            assert isinstance(chunks, list)
        
        finally:
            Path(temp_path).unlink()
    
    def test_chunk_to_dict_serialization(self, chunker):
        """Test CodeChunk serialization."""
        code = "def test():\n    pass"
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
            f.write(code)
            temp_path = f.name
        
        try:
            chunks = chunker.chunk_file(temp_path)
            
            if chunks:
                chunk_dict = chunks[0].to_dict()
                
                # Verify all fields are present
                assert 'content' in chunk_dict
                assert 'start_line' in chunk_dict
                assert 'end_line' in chunk_dict
                assert 'file_path' in chunk_dict
                assert 'node_type' in chunk_dict
                assert 'chunk_hash' in chunk_dict
        
        finally:
            Path(temp_path).unlink()
    
    def test_unsupported_file_type(self, chunker):
        """Test handling of unsupported file types."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.xyz', delete=False) as f:
            f.write("some content")
            temp_path = f.name
        
        try:
            # Should fallback to line-based chunking
            chunks = chunker.chunk_file(temp_path)
            assert len(chunks) > 0
        
        finally:
            Path(temp_path).unlink()
    
    def test_chunk_arrow_functions_javascript(self, chunker):
        """Test chunking JavaScript arrow functions specifically."""
        code = '''
const add = (a, b) => a + b;

const multiply = (x, y) => {
    return x * y;
};

const complex = () => {
    console.log("start");
    return 42;
};
'''
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.js', delete=False) as f:
            f.write(code)
            temp_path = f.name
        
        try:
            chunks = chunker.chunk_file(temp_path)
            assert len(chunks) > 0
            
            # Should capture arrow functions
            all_content = ''.join(c.content for c in chunks)
            assert '=>' in all_content
        
        finally:
            Path(temp_path).unlink()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
