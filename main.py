"""FastAPI entrypoint for Fakhir Academy.

Run with:
    python -m uvicorn main:app --reload --port 8000
"""

from backend.app import app

__all__ = ["app"]


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
