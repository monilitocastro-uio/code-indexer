"""
Merkle tree implementation for efficient change detection in codebases.
Based on Cursor's approach to track file changes efficiently.
"""
import hashlib
import json
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple
from dataclasses import dataclass, asdict


@dataclass
class MerkleNode:
    """Represents a node in the Merkle tree."""
    path: str
    hash: str
    is_file: bool
    children: Optional[Dict[str, 'MerkleNode']] = None

    def to_dict(self) -> dict:
        """Convert node to dictionary for serialization."""
        result = {
            'path': self.path,
            'hash': self.hash,
            'is_file': self.is_file
        }
        if self.children:
            result['children'] = {k: v.to_dict() for k, v in self.children.items()}
        return result

    @classmethod
    def from_dict(cls, data: dict) -> 'MerkleNode':
        """Create node from dictionary."""
        children = None
        if 'children' in data and data['children']:
            children = {k: cls.from_dict(v) for k, v in data['children'].items()}
        return cls(
            path=data['path'],
            hash=data['hash'],
            is_file=data['is_file'],
            children=children
        )


class MerkleTree:
    """
    Merkle tree for tracking codebase changes.
    Each file gets a hash, and directories get hashes based on their children.
    """
    
    def __init__(self, root_path: Path, ignore_patterns: Optional[List[str]] = None):
        self.root_path = Path(root_path)
        self.ignore_patterns = ignore_patterns or [
            '.git', '__pycache__', 'node_modules', '.venv', 'venv',
            '.env', '*.pyc', '.DS_Store', 'build', 'dist'
        ]
        self.root_node: Optional[MerkleNode] = None

    def _should_ignore(self, path: Path) -> bool:
        """Check if a path should be ignored based on patterns."""
        path_str = str(path)
        for pattern in self.ignore_patterns:
            if pattern.startswith('*'):
                if path_str.endswith(pattern[1:]):
                    return True
            elif pattern in path_str:
                return True
        return False

    def _hash_file(self, file_path: Path) -> str:
        """Compute SHA-256 hash of a file's contents."""
        try:
            hasher = hashlib.sha256()
            with open(file_path, 'rb') as f:
                # Read file in chunks to handle large files efficiently
                for chunk in iter(lambda: f.read(8192), b''):
                    hasher.update(chunk)
            return hasher.hexdigest()
        except Exception as e:
            # Return error hash if file cannot be read
            return hashlib.sha256(f"ERROR:{str(e)}".encode()).hexdigest()

    def _hash_directory(self, children_hashes: List[Tuple[str, str]]) -> str:
        """
        Compute hash of a directory based on its children's hashes.
        Children hashes are sorted to ensure deterministic ordering.
        """
        hasher = hashlib.sha256()
        # Sort by name for deterministic hashing
        for name, child_hash in sorted(children_hashes):
            hasher.update(f"{name}:{child_hash}".encode())
        return hasher.hexdigest()

    def build_tree(self) -> MerkleNode:
        """Build the Merkle tree for the entire codebase."""
        self.root_node = self._build_node(self.root_path)
        return self.root_node

    def _build_node(self, path: Path) -> MerkleNode:
        """Recursively build a Merkle node for a path."""
        if path.is_file():
            file_hash = self._hash_file(path)
            return MerkleNode(
                path=str(path.relative_to(self.root_path)),
                hash=file_hash,
                is_file=True
            )
        else:
            # Directory: build nodes for all children
            children = {}
            children_hashes = []
            
            try:
                for child_path in path.iterdir():
                    if self._should_ignore(child_path):
                        continue
                    
                    child_node = self._build_node(child_path)
                    children[child_path.name] = child_node
                    children_hashes.append((child_path.name, child_node.hash))
            except PermissionError:
                pass  # Skip directories we can't access
            
            dir_hash = self._hash_directory(children_hashes)
            
            return MerkleNode(
                path=str(path.relative_to(self.root_path)) if path != self.root_path else ".",
                hash=dir_hash,
                is_file=False,
                children=children
            )

    def compare_trees(self, old_tree: 'MerkleTree') -> Dict[str, Set[str]]:
        """
        Compare this tree with an old tree to find changes.
        Returns dict with 'added', 'modified', 'deleted' file paths.
        """
        if not self.root_node or not old_tree.root_node:
            raise ValueError("Both trees must be built before comparison")

        changes = {
            'added': set(),
            'modified': set(),
            'deleted': set()
        }

        self._compare_nodes(
            self.root_node,
            old_tree.root_node,
            changes
        )

        return changes

    def _compare_nodes(
        self,
        new_node: Optional[MerkleNode],
        old_node: Optional[MerkleNode],
        changes: Dict[str, Set[str]]
    ) -> None:
        """Recursively compare two nodes to find changes."""
        # Node was deleted
        if old_node and not new_node:
            self._mark_deleted(old_node, changes)
            return

        # Node was added
        if new_node and not old_node:
            self._mark_added(new_node, changes)
            return

        # Both exist, check if changed
        if new_node and old_node:
            if new_node.hash != old_node.hash:
                if new_node.is_file:
                    changes['modified'].add(new_node.path)
                else:
                    # Directory changed, recurse into children
                    old_children = old_node.children or {}
                    new_children = new_node.children or {}
                    
                    all_child_names = set(old_children.keys()) | set(new_children.keys())
                    
                    for child_name in all_child_names:
                        self._compare_nodes(
                            new_children.get(child_name),
                            old_children.get(child_name),
                            changes
                        )

    def _mark_deleted(self, node: MerkleNode, changes: Dict[str, Set[str]]) -> None:
        """Mark a node and all its children as deleted."""
        if node.is_file:
            changes['deleted'].add(node.path)
        elif node.children:
            for child in node.children.values():
                self._mark_deleted(child, changes)

    def _mark_added(self, node: MerkleNode, changes: Dict[str, Set[str]]) -> None:
        """Mark a node and all its children as added."""
        if node.is_file:
            changes['added'].add(node.path)
        elif node.children:
            for child in node.children.values():
                self._mark_added(child, changes)

    def get_root_hash(self) -> str:
        """Get the root hash of the tree."""
        if not self.root_node:
            raise ValueError("Tree must be built first")
        return self.root_node.hash

    def save(self, output_path: Path) -> None:
        """Save the Merkle tree to a file."""
        if not self.root_node:
            raise ValueError("Tree must be built first")
        
        data = {
            'root_path': str(self.root_path),
            'root_node': self.root_node.to_dict()
        }
        
        with open(output_path, 'w') as f:
            json.dump(data, f, indent=2)

    @classmethod
    def load(cls, input_path: Path) -> 'MerkleTree':
        """Load a Merkle tree from a file."""
        with open(input_path, 'r') as f:
            data = json.load(f)
        
        tree = cls(Path(data['root_path']))
        tree.root_node = MerkleNode.from_dict(data['root_node'])
        return tree

    def get_all_files(self) -> List[str]:
        """Get list of all file paths in the tree."""
        if not self.root_node:
            return []
        
        files = []
        self._collect_files(self.root_node, files)
        return files

    def _collect_files(self, node: MerkleNode, files: List[str]) -> None:
        """Recursively collect all file paths from the tree."""
        if node.is_file:
            files.append(node.path)
        elif node.children:
            for child in node.children.values():
                self._collect_files(child, files)
