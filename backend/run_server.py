"""PyInstaller standalone entrypoint for STUDIO AL-SHAYEB FastAPI backend."""
import os
import uvicorn
from app.main import app


if __name__ == "__main__":
    host = os.environ.get("APP_HOST", "127.0.0.1")
    port = int(os.environ.get("APP_PORT", "8765"))
    uvicorn.run(app, host=host, port=port, log_level="warning")
