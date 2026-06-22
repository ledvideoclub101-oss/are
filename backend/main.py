"""
Are AI Baby — Entry point.

Run with:
    python -m backend.main
    # or
    uvicorn backend.main:app --host 0.0.0.0 --port 8000
"""

import uvicorn
from .api import app


def main():
    """Run the FastAPI server."""
    uvicorn.run(
        "backend.api:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info",
    )


if __name__ == "__main__":
    main()
