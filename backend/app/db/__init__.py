# backend/app/db/__init__.py
from .database import DatabaseManager, get_db

__all__ = ["DatabaseManager", "get_db"]
