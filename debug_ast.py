"""
Debug script to see actual AST node types from tree-sitter.
"""
from src.chunker import CodeChunker

# JavaScript test code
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

# TypeScript test code
ts_code = '''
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

def print_ast(node, source_code, indent=0):
    """Recursively print AST structure."""
    text = source_code[node.start_byte:node.end_byte]
    # Truncate text for display
    text_preview = text[:50].replace('\n', '\\n') if text else ''
    print(f"{'  ' * indent}{node.type} | {text_preview}...")

chunker = CodeChunker()

print("=" * 80)
print("JAVASCRIPT AST:")
print("=" * 80)
js_parser = chunker.parsers['javascript']
js_tree = js_parser.parse(bytes(js_code, 'utf-8'))

def traverse_and_print(node, code, indent=0):
    print(f"{'  ' * indent}[{node.type}]", end='')
    if node.child_count == 0:
        text = code[node.start_byte:node.end_byte][:30].replace('\n', ' ')
        print(f" '{text}'")
    else:
        print()
    for child in node.children:
        traverse_and_print(child, code, indent + 1)

traverse_and_print(js_tree.root_node, js_code)

print("\n" + "=" * 80)
print("TYPESCRIPT AST:")
print("=" * 80)
ts_parser = chunker.parsers['typescript']
ts_tree = ts_parser.parse(bytes(ts_code, 'utf-8'))
traverse_and_print(ts_tree.root_node, ts_code)

print("\n" + "=" * 80)
print("CHUNK NODE TYPES WE'RE LOOKING FOR:")
print("=" * 80)
print(f"JavaScript: {chunker.CHUNK_NODE_TYPES['javascript']}")
print(f"TypeScript: {chunker.CHUNK_NODE_TYPES['typescript']}")
