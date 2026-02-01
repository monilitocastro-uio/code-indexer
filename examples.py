"""
Example usage of the codebase indexer.
"""
from pathlib import Path
from src.indexer import CodebaseIndexer
from src.embeddings import EmbeddingGenerator


def example_index_and_search():
    """Example: Index a codebase and perform searches."""
    
    # Path to your codebase
    codebase_path = "./sample_codebase"  # Change to your codebase path
    
    print("="*80)
    print("Semantic Codebase Indexer - Example")
    print("="*80)
    
    # Initialize the indexer
    print("\n1. Initializing indexer...")
    indexer = CodebaseIndexer(
        codebase_path=codebase_path,
        db_path="./data/vector_db",
        max_chunk_tokens=1000
    )
    
    # Index the codebase
    print("\n2. Indexing codebase...")
    stats = indexer.index_codebase(force_reindex=False)
    
    print(f"\nIndexing complete!")
    print(f"  - Total chunks: {stats['total_chunks']}")
    print(f"  - Total files: {stats['total_files']}")
    
    # Perform searches
    print("\n3. Performing semantic searches...")
    
    queries = [
        "authentication and user login",
        "database connection setup",
        "error handling middleware",
        "API endpoint definitions"
    ]
    
    for query in queries:
        print(f"\n{'='*80}")
        print(f"Query: '{query}'")
        print('='*80)
        
        results = indexer.search(query, n_results=3)
        
        if results:
            for i, result in enumerate(results, 1):
                metadata = result['metadata']
                print(f"\nResult {i}:")
                print(f"  File: {metadata['file_path']}")
                print(f"  Lines: {metadata['start_line']}-{metadata['end_line']}")
                print(f"  Type: {metadata['node_type']}")
                print(f"  Content Preview:")
                
                # Show first 200 characters
                content = result['content'][:200]
                if len(result['content']) > 200:
                    content += "..."
                
                for line in content.split('\n')[:5]:
                    print(f"    {line}")
        else:
            print("  No results found.")
    
    # Show statistics
    print(f"\n{'='*80}")
    print("Final Statistics")
    print('='*80)
    stats = indexer.get_stats()
    print(f"Codebase: {stats['codebase_path']}")
    print(f"Total chunks indexed: {stats['total_chunks']}")
    print(f"Total files indexed: {stats['total_files']}")
    print(f"Database location: {stats['db_path']}")


def example_incremental_update():
    """Example: Demonstrate incremental updates."""
    
    codebase_path = "./sample_codebase"
    
    print("\n" + "="*80)
    print("Incremental Update Example")
    print("="*80)
    
    indexer = CodebaseIndexer(codebase_path=codebase_path)
    
    # First index
    print("\n1. Initial indexing...")
    stats1 = indexer.index_codebase(force_reindex=True)
    print(f"   Indexed {stats1['total_chunks']} chunks")
    
    # Simulate file change
    print("\n2. Now modify a file in your codebase...")
    input("   Press Enter after making changes...")
    
    # Incremental update
    print("\n3. Running incremental update...")
    stats2 = indexer.index_codebase(force_reindex=False)
    print(f"   Index now has {stats2['total_chunks']} chunks")
    print("   Only changed files were reindexed!")


def example_custom_embedding():
    """Example: Use custom embedding generator."""
    
    from src.embeddings import LocalEmbeddingGenerator
    
    print("\n" + "="*80)
    print("Custom Embedding Generator Example")
    print("="*80)
    
    # Use local embeddings (no API key needed)
    print("\nUsing local sentence-transformer model...")
    
    try:
        local_embedder = LocalEmbeddingGenerator(model_name="all-MiniLM-L6-v2")
        
        indexer = CodebaseIndexer(
            codebase_path="./sample_codebase",
            embedding_generator=local_embedder
        )
        
        print("Indexing with local embeddings...")
        stats = indexer.index_codebase()
        print(f"Indexed {stats['total_chunks']} chunks using local model")
        
    except ImportError:
        print("Error: sentence-transformers not installed")
        print("Install with: pip install sentence-transformers")


if __name__ == "__main__":
    # Run the examples
    print("\nChoose an example to run:")
    print("1. Basic indexing and search")
    print("2. Incremental update demo")
    print("3. Custom embedding generator")
    
    choice = input("\nEnter choice (1-3): ").strip()
    
    if choice == "1":
        example_index_and_search()
    elif choice == "2":
        example_incremental_update()
    elif choice == "3":
        example_custom_embedding()
    else:
        print("Invalid choice. Running basic example...")
        example_index_and_search()
