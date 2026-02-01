"""
Test the merge logic.
"""
from src.chunker import CodeChunker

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

# Get chunk nodes
chunk_nodes = chunker._find_chunk_nodes(js_tree.root_node, 'javascript')
print(f"Found {len(chunk_nodes)} chunk nodes:")
for i, node in enumerate(chunk_nodes, 1):
    text = js_code[node.start_byte:node.end_byte]
    tokens = len(text) // 4
    print(f"  {i}. {node.type} - {tokens} tokens (~{len(text)} chars)")
    print(f"     Preview: {text[:50].replace(chr(10), ' ')}...")

print(f"\nmin_chunk_tokens = {chunker.min_chunk_tokens}")
print(f"\nAfter merging:")
merged = chunker._merge_small_nodes(chunk_nodes, js_code)
print(f"Merged to {len(merged)} nodes:")
for i, node in enumerate(merged, 1):
    text = js_code[node.start_byte:node.end_byte]
    print(f"  {i}. {node.type}")
    print(f"     Preview: {text[:50].replace(chr(10), ' ')}...")
