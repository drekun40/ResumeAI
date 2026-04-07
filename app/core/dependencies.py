"""FastAPI dependency injection helpers."""

from __future__ import annotations

from app.core.config import Settings, settings


def get_settings() -> Settings:
    return settings
