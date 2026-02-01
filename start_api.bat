@echo off
echo ========================================
echo Starting Semantic Codebase Indexer API
echo ========================================
echo.
echo API will be available at: http://localhost:8000
echo Interactive docs at: http://localhost:8000/docs
echo.
echo Press CTRL+C to stop the server
echo.

uvicorn src.api:app --host 0.0.0.0 --port 8000 --reload
