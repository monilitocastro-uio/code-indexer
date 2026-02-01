"""
Command-line interface for the codebase indexer.
"""
import os
import sys
from pathlib import Path
import click
from dotenv import load_dotenv

from .indexer import CodebaseIndexer
from .embeddings import EmbeddingGenerator


load_dotenv()


@click.group()
def main():
    """
    Semantic codebase indexer.
    
    Index codebases using Merkle trees and embeddings for fast semantic search.
    """
    pass


@main.command()
@click.argument('codebase_path', type=click.Path(exists=True))
@click.option('--db-path', default='./data/vector_db', help='Vector database path')
@click.option('--force', is_flag=True, help='Force complete reindexing')
@click.option('--api-key', help='OpenAI API key (overrides .env)')
def index(codebase_path: str, db_path: str, force: bool, api_key: str):
    """
    Index a codebase for semantic search.
    
    CODEBASE_PATH: Path to the codebase directory to index
    """
    try:
        # Initialize embedding generator
        embedding_gen = EmbeddingGenerator(api_key=api_key) if api_key else EmbeddingGenerator()
        
        # Initialize indexer
        indexer = CodebaseIndexer(
            codebase_path=codebase_path,
            db_path=db_path,
            embedding_generator=embedding_gen
        )
        
        # Index the codebase
        stats = indexer.index_codebase(force_reindex=force)
        
        # Print statistics
        click.echo("\n" + "="*50)
        click.echo("Indexing Statistics:")
        click.echo("="*50)
        click.echo(f"Codebase: {stats['codebase_path']}")
        click.echo(f"Total chunks: {stats['total_chunks']}")
        click.echo(f"Total files: {stats['total_files']}")
        click.echo(f"Database: {stats['db_path']}")
        click.echo("="*50)
        
    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)


@main.command()
@click.argument('query')
@click.option('--codebase', required=True, type=click.Path(exists=True), 
              help='Path to the indexed codebase')
@click.option('--db-path', default='./data/vector_db', help='Vector database path')
@click.option('--n-results', default=10, help='Number of results to return')
@click.option('--file-filter', help='Filter results by file path')
@click.option('--api-key', help='OpenAI API key (overrides .env)')
def search(query: str, codebase: str, db_path: str, n_results: int, 
           file_filter: str, api_key: str):
    """
    Search the indexed codebase.
    
    QUERY: Natural language search query
    """
    try:
        # Initialize embedding generator
        embedding_gen = EmbeddingGenerator(api_key=api_key) if api_key else EmbeddingGenerator()
        
        # Initialize indexer
        indexer = CodebaseIndexer(
            codebase_path=codebase,
            db_path=db_path,
            embedding_generator=embedding_gen
        )
        
        # Perform search
        results = indexer.search(
            query=query,
            n_results=n_results,
            file_filter=file_filter
        )
        
        # Display results
        click.echo("\n" + "="*80)
        click.echo(f"Search Results for: '{query}'")
        click.echo("="*80 + "\n")
        
        if not results:
            click.echo("No results found.")
            return
        
        for i, result in enumerate(results, 1):
            metadata = result['metadata']
            click.echo(f"Result {i}:")
            click.echo(f"  File: {metadata['file_path']}")
            click.echo(f"  Lines: {metadata['start_line']}-{metadata['end_line']}")
            click.echo(f"  Type: {metadata['node_type']}")
            if result['distance'] is not None:
                click.echo(f"  Distance: {result['distance']:.4f}")
            click.echo(f"\n  Content Preview:")
            
            # Show first 300 characters
            content = result['content'][:300]
            if len(result['content']) > 300:
                content += "..."
            
            for line in content.split('\n'):
                click.echo(f"    {line}")
            
            click.echo("\n" + "-"*80 + "\n")
        
    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)


@main.command()
@click.option('--codebase', required=True, type=click.Path(exists=True),
              help='Path to the indexed codebase')
@click.option('--db-path', default='./data/vector_db', help='Vector database path')
def stats(codebase: str, db_path: str):
    """Show indexing statistics."""
    try:
        indexer = CodebaseIndexer(
            codebase_path=codebase,
            db_path=db_path
        )
        
        stats = indexer.get_stats()
        
        click.echo("\n" + "="*50)
        click.echo("Index Statistics:")
        click.echo("="*50)
        click.echo(f"Codebase: {stats['codebase_path']}")
        click.echo(f"Total chunks: {stats['total_chunks']}")
        click.echo(f"Total files: {stats['total_files']}")
        click.echo(f"Database: {stats['db_path']}")
        click.echo("="*50 + "\n")
        
    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)


@main.command()
@click.option('--codebase', required=True, type=click.Path(exists=True),
              help='Path to the indexed codebase')
@click.option('--db-path', default='./data/vector_db', help='Vector database path')
@click.confirmation_option(prompt='Are you sure you want to clear the index?')
def clear(codebase: str, db_path: str):
    """Clear the index for a codebase."""
    try:
        indexer = CodebaseIndexer(
            codebase_path=codebase,
            db_path=db_path
        )
        
        indexer.clear_index()
        click.echo("Index cleared successfully.")
        
    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)


if __name__ == '__main__':
    main()
