"""Backward-compatible re-export; actual logic lives in WagonManager."""
# This module is kept so existing imports do not break during migration.
from app.services.wagon_manager import WagonManager as VideoService

__all__ = ["VideoService"]
