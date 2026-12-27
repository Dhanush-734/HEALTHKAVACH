"""Application settings loaded from environment variables."""

from functools import lru_cache
from pathlib import Path
from typing import List, Optional

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    """Environment-backed runtime configuration for HEALTH KAVACH AI."""

    model_config = SettingsConfigDict(
        env_file=str(PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = Field(default="HEALTH KAVACH AI", alias="APP_NAME")
    app_tagline: str = Field(
        default="Protecting Data. Empowering Research.",
        alias="APP_TAGLINE",
    )
    app_env: str = Field(default="development", alias="APP_ENV")
    app_phase: int = Field(default=0, alias="APP_PHASE")
    app_debug: bool = Field(default=False, alias="APP_DEBUG")

    backend_host: str = Field(default="127.0.0.1", alias="BACKEND_HOST")
    backend_port: int = Field(default=8000, alias="BACKEND_PORT")
    cors_origins_raw: str = Field(
        default="http://localhost:5173,http://127.0.0.1:5173",
        alias="CORS_ORIGINS",
    )

    raw_data_dir: str = Field(
        default="../coherent-clinical-data-csv",
        alias="CLINIQ_RAW_DATA_DIR",
    )
    processed_data_dir: str = Field(
        default="./data/processed",
        alias="CLINIQ_PROCESSED_DATA_DIR",
    )
    duckdb_path: str = Field(
        default="./data/processed/cliniq.duckdb",
        alias="CLINIQ_DUCKDB_PATH",
    )
    reports_dir: str = Field(default="./reports", alias="CLINIQ_REPORTS_DIR")
    frontend_dist_dir: str = Field(default="./frontend/dist", alias="FRONTEND_DIST_DIR")

    hmac_secret: Optional[str] = Field(
        default=None,
        alias="CLINIQ_HMAC_SECRET",
    )
    pseudonym_salt: str = Field(
        default="CHANGE_ME_LOCAL_ONLY",
        alias="CLINIQ_PSEUDONYM_SALT",
    )
    min_cohort_threshold: int = Field(default=10, alias="CLINIQ_MIN_COHORT_THRESHOLD")

    @property
    def cors_origins(self) -> List[str]:
        """Return parsed CORS origins list."""
        return [
            origin.strip()
            for origin in self.cors_origins_raw.split(",")
            if origin.strip()
        ]


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached application settings instance."""
    return Settings()
