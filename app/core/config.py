from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    database_url: str = os.getenv("DATABASE_URL", "data/mock_interviewer.db")
    groq_api_key: str = os.getenv("GROQ_API_KEY", "")
    groq_model: str = os.getenv("GROQ_MODEL", "llama3-70b-8192")
    question_count: int = int(os.getenv("QUESTION_COUNT", "5"))
    backend_url: str = os.getenv("BACKEND_URL", "http://127.0.0.1:8000")
    use_backend_api: bool = os.getenv("USE_BACKEND_API", "false").lower() == "true"

    @property
    def database_path(self) -> Path:
        return Path(self.database_url)


settings = Settings()
