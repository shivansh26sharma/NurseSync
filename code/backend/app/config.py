"""Runtime configuration, read from environment variables.

Defaults are chosen so `uvicorn app.main:app` works on a fresh checkout with no
setup: SQLite file database, local uploads folder. For a hospital deployment set
DATABASE_URL to a PostgreSQL URL and SECRET_KEY to a long random value.
"""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent          # code/backend
REPO_CODE_DIR = BASE_DIR.parent                              # code/


class Settings:
    def __init__(self) -> None:
        self.database_url: str = os.getenv("DATABASE_URL", f"sqlite:///{BASE_DIR / 'nursesync.db'}")
        self.secret_key: str = os.getenv("SECRET_KEY", "dev-only-change-me-in-production")
        self.token_minutes: int = int(os.getenv("TOKEN_MINUTES", "480"))
        self.upload_dir: Path = Path(os.getenv("UPLOAD_DIR", str(BASE_DIR / "recordings")))
        self.whisper_model: str = os.getenv("WHISPER_MODEL", "base")
        self.whisper_prompt: bool = os.getenv("WHISPER_PROMPT", "true").lower() in ("1", "true", "yes")
        self.frontend_dir: Path = Path(os.getenv("FRONTEND_DIR", str(REPO_CODE_DIR / "frontend")))
        self.cors_origins = [o for o in os.getenv("CORS_ORIGINS", "").split(",") if o]
        self.pending_hours: int = int(os.getenv("PENDING_HOURS", "12"))
        # Optional local language model (Ollama). Off by default so the app runs without it.
        self.llm_enabled: bool = os.getenv("LLM_ENABLED", "false").lower() in ("1", "true", "yes")
        self.ollama_url: str = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434")
        self.llm_model: str = os.getenv("LLM_MODEL", "llama3.2:3b")
        self.llm_timeout: int = int(os.getenv("LLM_TIMEOUT", "120"))


settings = Settings()
