"""Application configuration via pydantic-settings."""
from __future__ import annotations

from functools import lru_cache
from typing import Annotated

from pydantic import Field, computed_field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Strongly-typed application settings loaded from environment / .env."""

    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    # App
    app_name: str = "railway-monitoring"
    log_level: str = "INFO"

    # Database
    postgres_user: str = "railway"
    postgres_password: str = "railway"
    postgres_db: str = "railway_monitoring"
    postgres_host: str = "db"
    postgres_port: int = 5432

    # YOLO
    model_path: str = "weights/best.pt"
    confidence_threshold: float = 0.4
    device: str = "cpu"

    # Video
    video_folder: str = "videos"
    frame_width: int = 1280
    frame_height: int = 720
    wagons: Annotated[str, Field(default="wagon1,wagon2,wagon3,wagon4,wagon5")]

    # Events
    events_dir: str = "events"
    alarm_classes: Annotated[str, Field(default="Human,Barrier")]
    dedup_seconds: float = 2.0

    @computed_field  # type: ignore[prop-decorator]
    @property
    def database_url(self) -> str:
        """Async-free SQLAlchemy 2.0 URL using psycopg3 driver."""
        return (
            f"postgresql+psycopg://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )

    @computed_field  # type: ignore[prop-decorator]
    @property
    def alarm_class_set(self) -> set[str]:
        """Alarm class names as a set."""
        return {c.strip() for c in self.alarm_classes.split(",") if c.strip()}

    @computed_field  # type: ignore[prop-decorator]
    @property
    def wagon_list(self) -> list[str]:
        """Ordered list of wagon IDs."""
        return [w.strip() for w in self.wagons.split(",") if w.strip()]


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance (singleton)."""
    return Settings()
