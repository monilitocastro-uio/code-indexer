"""
AST-based code chunker using tree-sitter.
Splits code into semantically meaningful chunks based on the Abstract Syntax Tree.
"""
from pathlib import Path
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass
import tree_sitter_python as tspython
import tree_sitter_javascript as tsjavascript
import tree_sitter_typescript as tstypescript
from tree_sitter import Language, Parser, Node


@dataclass
class CodeChunk:
    """Represents a chunk of code."""
    content: str
    start_line: int
    end_line: int
    file_path: str
    node_type: str
    chunk_hash: str

    def to_dict(self) -> dict:
        """Convert to dictionary for serialization."""
        return {
            'content': self.content,
            'start_line': self.start_line,
            'end_line': self.end_line,
            'file_path': self.file_path,
            'node_type': self.node_type,
            'chunk_hash': self.chunk_hash
        }


class CodeChunker:
    """
    Chunks source code using AST-based splitting.
    Uses tree-sitter to parse code and split at semantic boundaries.
    """
    
    # Language configurations
    LANGUAGE_EXTENSIONS = {
        '.py': 'python',
        '.js': 'javascript',
        '.jsx': 'javascript',
        '.ts': 'typescript',
        '.tsx': 'tsx',
    }
    
    # Node types that represent semantic boundaries
    CHUNK_NODE_TYPES = {
        'python': ['function_definition', 'class_definition', 'decorated_definition'],
        'javascript': ['function_declaration', 'class_declaration', 'method_definition', 
                      'arrow_function', 'function_expression'],
        'typescript': ['function_declaration', 'class_declaration', 'method_definition',
                      'arrow_function', 'function_expression', 'interface_declaration',
                      'type_alias_declaration'],
        'tsx': ['function_declaration', 'class_declaration', 'method_definition',
               'arrow_function', 'function_expression', 'interface_declaration',
               'jsx_element'],
    }

    def __init__(self, max_chunk_tokens: int = 1000, min_chunk_tokens: int = 50):
        self.max_chunk_tokens = max_chunk_tokens
        self.min_chunk_tokens = min_chunk_tokens
        self.parsers: Dict[str, Parser] = {}
        self._initialize_parsers()

    def _initialize_parsers(self) -> None:
        """Initialize tree-sitter parsers for supported languages."""
        # Python
        PY_LANGUAGE = Language(tspython.language())
        parser = Parser(PY_LANGUAGE)
        self.parsers['python'] = parser

        # JavaScript
        JS_LANGUAGE = Language(tsjavascript.language())
        parser = Parser(JS_LANGUAGE)
        self.parsers['javascript'] = parser

        # TypeScript
        TS_LANGUAGE = Language(tstypescript.language_typescript())
        parser = Parser(TS_LANGUAGE)
        self.parsers['typescript'] = parser

        # TSX
        TSX_LANGUAGE = Language(tstypescript.language_tsx())
        parser = Parser(TSX_LANGUAGE)
        self.parsers['tsx'] = parser

    def get_language(self, file_path: str) -> Optional[str]:
        """Determine language from file extension."""
        ext = Path(file_path).suffix.lower()
        return self.LANGUAGE_EXTENSIONS.get(ext)

    def chunk_file(self, file_path: str) -> List[CodeChunk]:
        """
        Chunk a source code file into semantic pieces.
        Returns list of CodeChunk objects.
        """
        language = self.get_language(file_path)
        if not language:
            # Fallback to simple line-based chunking for unsupported languages
            return self._chunk_by_lines(file_path)

        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                source_code = f.read()
        except Exception as e:
            print(f"Error reading {file_path}: {e}")
            return []

        return self.chunk_code(source_code, file_path, language)

    def chunk_code(self, source_code: str, file_path: str, language: str) -> List[CodeChunk]:
        """
        Chunk source code using AST-based splitting.
        """
        parser = self.parsers.get(language)
        if not parser:
            return []

        # Parse the code
        tree = parser.parse(bytes(source_code, 'utf-8'))
        root_node = tree.root_node

        # Extract chunks
        chunks = []
        chunk_nodes = self._find_chunk_nodes(root_node, language)

        if not chunk_nodes:
            # If no semantic chunks found, fallback to line-based
            return self._chunk_by_lines(file_path)

        # Merge small adjacent chunks
        merged_nodes = self._merge_small_nodes(chunk_nodes, source_code)

        # Create CodeChunk objects
        for node in merged_nodes:
            chunk_content = self._get_node_text(node, source_code)
            
            # Estimate token count (rough approximation: 1 token ~= 4 chars)
            estimated_tokens = len(chunk_content) // 4
            
            # If chunk is too large, split it further
            if estimated_tokens > self.max_chunk_tokens:
                sub_chunks = self._split_large_chunk(node, source_code, file_path, language)
                chunks.extend(sub_chunks)
            else:
                chunks.append(self._create_chunk(node, chunk_content, file_path))

        return chunks

    def _find_chunk_nodes(self, root_node: Node, language: str) -> List[Node]:
        """
        Find all nodes that should be treated as chunk boundaries.
        """
        chunk_types = self.CHUNK_NODE_TYPES.get(language, [])
        chunk_nodes = []

        def traverse(node: Node) -> None:
            if node.type in chunk_types:
                chunk_nodes.append(node)
            else:
                # Only traverse children if this isn't a chunk node
                for child in node.children:
                    traverse(child)

        traverse(root_node)
        return chunk_nodes

    def _merge_small_nodes(self, nodes: List[Node], source_code: str) -> List[Node]:
        """
        Merge adjacent nodes that are too small.
        
        For semantic chunking, we keep all top-level semantic units (functions, classes, etc.)
        even if they're small, rather than merging them and losing semantic boundaries.
        """
        # Don't merge - preserve semantic boundaries
        # Each function, class, etc. should be its own chunk
        return nodes

    def _split_large_chunk(
        self, 
        node: Node, 
        source_code: str, 
        file_path: str,
        language: str
    ) -> List[CodeChunk]:
        """
        Split a large chunk into smaller pieces.
        Tries to split at child node boundaries first, then falls back to line-based splitting.
        """
        chunks = []
        node_text = self._get_node_text(node, source_code)
        estimated_tokens = len(node_text) // 4
        
        # Try to split by child nodes
        children = [child for child in node.children if child.type != 'comment']
        
        if len(children) > 1:
            current_group = []
            current_size = 0
            
            for child in children:
                child_text = self._get_node_text(child, source_code)
                child_tokens = len(child_text) // 4
                
                if current_size + child_tokens > self.max_chunk_tokens and current_group:
                    # Create chunk from current group
                    group_text = source_code[current_group[0].start_byte:current_group[-1].end_byte]
                    chunks.append(self._create_chunk(current_group[0], group_text, file_path))
                    current_group = [child]
                    current_size = child_tokens
                else:
                    current_group.append(child)
                    current_size += child_tokens
            
            # Add remaining group
            if current_group:
                group_text = source_code[current_group[0].start_byte:current_group[-1].end_byte]
                chunks.append(self._create_chunk(current_group[0], group_text, file_path))
        
        # If we couldn't split by children or still have chunks that are too large,
        # fall back to line-based splitting
        if not chunks or any(len(chunk.content) // 4 > self.max_chunk_tokens for chunk in chunks):
            chunks = []
            lines = node_text.split('\n')
            chunk_lines = []
            current_tokens = 0
            start_line = node.start_point[0] + 1
            
            for i, line in enumerate(lines):
                line_tokens = len(line) // 4
                
                if current_tokens + line_tokens > self.max_chunk_tokens and chunk_lines:
                    # Create chunk from accumulated lines
                    content = '\n'.join(chunk_lines)
                    import hashlib
                    chunk_hash = hashlib.sha256(content.encode()).hexdigest()[:16]
                    
                    chunks.append(CodeChunk(
                        content=content,
                        start_line=start_line,
                        end_line=start_line + len(chunk_lines) - 1,
                        file_path=file_path,
                        node_type=node.type,
                        chunk_hash=chunk_hash
                    ))
                    
                    chunk_lines = [line]
                    current_tokens = line_tokens
                    start_line = node.start_point[0] + 1 + i
                else:
                    chunk_lines.append(line)
                    current_tokens += line_tokens
            
            # Add remaining lines
            if chunk_lines:
                content = '\n'.join(chunk_lines)
                import hashlib
                chunk_hash = hashlib.sha256(content.encode()).hexdigest()[:16]
                
                chunks.append(CodeChunk(
                    content=content,
                    start_line=start_line,
                    end_line=start_line + len(chunk_lines) - 1,
                    file_path=file_path,
                    node_type=node.type,
                    chunk_hash=chunk_hash
                ))
        
        return chunks

    def _get_node_text(self, node: Node, source_code: str) -> str:
        """Extract text content of a node."""
        return source_code[node.start_byte:node.end_byte]

    def _create_chunk(self, node: Node, content: str, file_path: str) -> CodeChunk:
        """Create a CodeChunk from a node."""
        import hashlib
        
        chunk_hash = hashlib.sha256(content.encode()).hexdigest()[:16]
        
        return CodeChunk(
            content=content,
            start_line=node.start_point[0] + 1,  # Convert to 1-indexed
            end_line=node.end_point[0] + 1,
            file_path=file_path,
            node_type=node.type,
            chunk_hash=chunk_hash
        )

    def _chunk_by_lines(self, file_path: str) -> List[CodeChunk]:
        """
        Fallback chunking strategy: split by lines.
        Used for unsupported file types.
        """
        import hashlib
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                lines = f.readlines()
        except Exception:
            return []

        chunks = []
        chunk_lines = []
        chunk_start = 1
        current_tokens = 0

        for i, line in enumerate(lines, 1):
            line_tokens = len(line) // 4
            
            if current_tokens + line_tokens > self.max_chunk_tokens and chunk_lines:
                # Create chunk
                content = ''.join(chunk_lines)
                chunk_hash = hashlib.sha256(content.encode()).hexdigest()[:16]
                
                chunks.append(CodeChunk(
                    content=content,
                    start_line=chunk_start,
                    end_line=i - 1,
                    file_path=file_path,
                    node_type='lines',
                    chunk_hash=chunk_hash
                ))
                
                chunk_lines = [line]
                chunk_start = i
                current_tokens = line_tokens
            else:
                chunk_lines.append(line)
                current_tokens += line_tokens

        # Add remaining lines
        if chunk_lines:
            content = ''.join(chunk_lines)
            chunk_hash = hashlib.sha256(content.encode()).hexdigest()[:16]
            
            chunks.append(CodeChunk(
                content=content,
                start_line=chunk_start,
                end_line=len(lines),
                file_path=file_path,
                node_type='lines',
                chunk_hash=chunk_hash
            ))

        return chunks
