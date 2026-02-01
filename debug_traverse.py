"""
Debug what _find_chunk_nodes actually sees.
"""
from src.chunker import CodeChunker
from tree_sitter import Node

js_code = '''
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

chunker = CodeChunker()
js_parser = chunker.parsers['javascript']
js_tree = js_parser.parse(bytes(js_code, 'utf-8'))

chunk_types = chunker.CHUNK_NODE_TYPES['javascript']
print("Looking for these types:", chunk_types)
print("\n" + "=" * 80)
print("TRAVERSAL:")
print("=" * 80)

def debug_traverse(node: Node, indent=0):
    is_chunk = node.type in chunk_types
    marker = "✅ CHUNK!" if is_chunk else ""
    print(f"{'  ' * indent}[{node.type}] {marker}")
    
    if not is_chunk:  # Only traverse children if not a chunk node
        for child in node.children:
            debug_traverse(child, indent + 1)

debug_traverse(js_tree.root_node)
