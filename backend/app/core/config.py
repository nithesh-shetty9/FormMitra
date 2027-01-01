"""All configuration comes from environment variables or backend/.env."""
from functools import lru_cache
from pathlib import Path

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=BACKEND_DIR / ".env", extra="ignore")

    # Required: there is deliberately no default, so no credentials live in code.
    database_url: SecretStr
    cors_origins: str = "http://localhost:5173"

    models_dir: Path = BACKEND_DIR / "models_store"
    whisper_model_dir: str = "faster-whisper-large-v3"
    whisper_device: str = "auto"
    whisper_compute_type: str = "default"
    translation_model_dir: str = "indictrans2-indic-en-dist-200M"
    translation_device: str = "auto"

    max_audio_bytes: int = Field(10 * 1024 * 1024, gt=0)
    max_audio_seconds: int = Field(120, gt=0)
    allow_submission_delete: bool = True
    auth_required: bool = True
    token_ttl_hours: int = Field(12, gt=0, le=24 * 30)

    def model_path(self, name: str) -> Path:
        path = Path(name)
        base = self.models_dir if self.models_dir.is_absolute() else BACKEND_DIR / self.models_dir
        return path if path.is_absolute() else base / path

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
