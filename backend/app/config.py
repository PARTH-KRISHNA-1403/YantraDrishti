"""Application configuration loaded from environment / backend/.env."""

from __future__ import annotations

import os
from pathlib import Path
from typing import List

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = BACKEND_DIR.parent

load_dotenv(BACKEND_DIR / ".env")


class Settings:
    """Centralized backend configuration."""

    APP_NAME: str = "YantraDrishti — Equipment Monitor API"
    APP_VERSION: str = "0.2.0"

    DATABASE_URL: str = os.getenv(
        "DATABASE_URL",
        f"sqlite:///{(BACKEND_DIR / 'factory_copilot.db').as_posix()}",
    )

    CORS_ORIGINS: List[str] = [
        origin.strip()
        for origin in os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",")
        if origin.strip()
    ]

    ML_ARTIFACTS_DIR: Path = Path(
        os.getenv("ML_ARTIFACTS_DIR", str(PROJECT_ROOT / "ml" / "artifacts"))
    )
    REPORTS_DIR: Path = Path(
        os.getenv("REPORTS_DIR", str(PROJECT_ROOT / "reports"))
    )

    # Documented risk band thresholds matching ml/preprocess.py
    RISK_LOW_MAX: float = float(os.getenv("RISK_LOW_MAX", "0.25"))
    RISK_MEDIUM_MAX: float = float(os.getenv("RISK_MEDIUM_MAX", "0.60"))

    # Optional LLM configuration (backend only)
    LLM_PROVIDER: str = os.getenv("LLM_PROVIDER", "none").lower()
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    ANTHROPIC_API_KEY: str = os.getenv("ANTHROPIC_API_KEY", "")
    LLM_MODEL: str = os.getenv("LLM_MODEL", "")


settings = Settings()
