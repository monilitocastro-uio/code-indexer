"""
Debug what chunks are actually found.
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

chunker = CodeChunker()

print("=" * 80)
print("JAVASCRIPT CHUNKS FOUND:")
print("=" * 80)
js_chunks = chunker.chunk_code(js_code, "test.js", "javascript")
print(f"Found {len(js_chunks)} chunks:")
for i, chunk in enumerate(js_chunks, 1):
    print(f"\n{i}. {chunk.node_type}:")
    print(f"   Lines {chunk.start_line}-{chunk.end_line}")
    print(f"   Preview: {chunk.content[:60].replace(chr(10), ' ')}...")

print("\n" + "=" * 80)
print("TYPESCRIPT CHUNKS FOUND:")
print("=" * 80)
ts_chunks = chunker.chunk_code(ts_code, "test.ts", "typescript")
print(f"Found {len(ts_chunks)} chunks:")
for i, chunk in enumerate(ts_chunks, 1):
    print(f"\n{i}. {chunk.node_type}:")
    print(f"   Lines {chunk.start_line}-{chunk.end_line}")
    print(f"   Preview: {chunk.content[:60].replace(chr(10), ' ')}...")
