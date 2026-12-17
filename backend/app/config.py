"""Application configuration loaded from environment / local .env."""
import sys
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
    BASE_DIR = Path(sys._MEIPASS)
else:
    BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_host: str = "127.0.0.1"
    app_port: int = 8765
    db_path: str = str(BASE_DIR / "data" / "studio_alshayeb.db")

    obs_ws_url: str = "ws://127.0.0.1:4455"
    obs_ws_password: str = ""
    obs_emergency_scene: str = "[SYS] EMERGENCY_SLATE"

    eulerstream_api_key: str = ""
    tiktools_api_key: str = ""
    toktikhq_api_key: str = ""
    toktikhq_base_url: str = "https://api.toktikhq.com/v1"

    ollama_enabled: bool = False
    ollama_url: str = "http://127.0.0.1:11434"
    ollama_model: str = "qwen2.5:7b"


settings = Settings()
