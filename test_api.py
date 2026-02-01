"""
Quick test script to verify the API server works.
"""
import requests
import time
import subprocess
import os
from pathlib import Path

API_URL = "http://localhost:8000"

def test_api():
    print("Testing API endpoints...")
    
    # Test 1: Health check
    print("\n1. Testing health check...")
    response = requests.get(f"{API_URL}/")
    print(f"   Status: {response.status_code}")
    print(f"   Response: {response.json()}")
    assert response.status_code == 200
    
    # Test 2: Index a small test codebase (this directory)
    print("\n2. Testing index endpoint...")
    test_path = Path(__file__).parent.parent.absolute()
    
    # Check if we have OPENAI_API_KEY
    api_key = os.getenv('OPENAI_API_KEY')
    if not api_key:
        print("   ⚠️  OPENAI_API_KEY not set - skipping index test")
        print("   Set OPENAI_API_KEY environment variable to test indexing")
    else:
        response = requests.post(
            f"{API_URL}/index",
            headers={"X-API-Key": api_key},
            json={
                "codebase_path": str(test_path),
                "force_reindex": False,
                "max_chunk_tokens": 500  # Small for faster test
            }
        )
        print(f"   Status: {response.status_code}")
        if response.status_code == 200:
            print(f"   Response: {response.json()}")
        else:
            print(f"   Error: {response.text}")
    
    # Test 3: Get stats (doesn't require API key)
    print("\n3. Testing stats endpoint...")
    response = requests.post(
        f"{API_URL}/stats",
        json={"codebase_path": str(test_path)}
    )
    print(f"   Status: {response.status_code}")
    print(f"   Response: {response.json()}")
    
    # Test 4: Search (requires API key)
    if api_key:
        print("\n4. Testing search endpoint...")
        response = requests.post(
            f"{API_URL}/search",
            headers={"X-API-Key": api_key},
            json={
                "codebase_path": str(test_path),
                "query": "merkle tree",
                "n_results": 3
            }
        )
        print(f"   Status: {response.status_code}")
        if response.status_code == 200:
            results = response.json()
            print(f"   Found {results['count']} results")
            if results['results']:
                print(f"   Top result: {results['results'][0]['file_path']}")
        else:
            print(f"   Error: {response.text}")
    
    print("\n✅ API tests completed!")
    print("\nTo test manually with curl:")
    print(f"  curl {API_URL}/")
    print(f"  curl -X POST {API_URL}/stats -H 'Content-Type: application/json' -d '{{\"codebase_path\": \"{test_path}\"}}'")

if __name__ == "__main__":
    print("=" * 60)
    print("API Test Script")
    print("=" * 60)
    print(f"\nMake sure the API server is running:")
    print("  uvicorn src.api:app --port 8000")
    print("\nOr in another terminal:")
    print("  python -m src.api")
    print("\nWaiting 3 seconds before testing...")
    time.sleep(3)
    
    try:
        test_api()
    except requests.exceptions.ConnectionError:
        print("\n❌ Could not connect to API server!")
        print("Make sure the server is running on http://localhost:8000")
        print("\nStart it with:")
        print("  uvicorn src.api:app --port 8000")
