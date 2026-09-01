# backend/app/db/database.py
import sqlite3
import os
import threading
from datetime import datetime, timezone
from typing import Optional, Dict, Any, List


class DatabaseManager:
    """Thread-safe SQLite Database Manager for SafeVision AI User Accounts."""
    
    _instance = None
    _lock = threading.Lock()

    def __new__(cls, db_path: Optional[str] = None):
        with cls._lock:
            if cls._instance is None:
                cls._instance = super(DatabaseManager, cls).__new__(cls)
                cls._instance._init_db(db_path)
            elif db_path is not None and getattr(cls._instance, "db_path", None) != db_path:
                cls._instance._init_db(db_path)
            return cls._instance

    def _init_db(self, db_path: Optional[str] = None):
        if db_path is None:
            # Default database file in project root
            base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
            self.db_path = os.path.join(base_dir, "safevision.db")
        else:
            self.db_path = db_path

        self._local = threading.local()
        self._create_tables()

    def _get_connection(self) -> sqlite3.Connection:
        if not hasattr(self._local, "connection") or self._local.connection is None:
            conn = sqlite3.connect(self.db_path, check_same_thread=False, timeout=10.0)
            conn.row_factory = sqlite3.Row
            # Enable WAL mode for high concurrency
            conn.execute("PRAGMA journal_mode=WAL;")
            self._local.connection = conn
        return self._local.connection

    def _create_tables(self):
        conn = sqlite3.connect(self.db_path, timeout=10.0)
        cursor = conn.cursor()
        
        # 1. Users table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT UNIQUE NOT NULL,
                full_name TEXT NOT NULL,
                phone_number TEXT,
                email TEXT,
                emergency_notes TEXT,
                preferred_language TEXT DEFAULT 'en-IN',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
        """)

        # 2. Emergency history table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS emergency_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                event_id TEXT NOT NULL,
                user_id TEXT,
                user_name TEXT,
                contact_name TEXT,
                contact_number TEXT,
                latitude REAL,
                longitude REAL,
                address TEXT,
                status TEXT NOT NULL,
                timestamp TEXT NOT NULL
            );
        """)

        conn.commit()
        conn.close()

    def upsert_user(
        self,
        user_id: str,
        full_name: str,
        phone_number: Optional[str] = None,
        email: Optional[str] = None,
        emergency_notes: Optional[str] = None,
        preferred_language: str = "en-IN"
    ) -> Dict[str, Any]:
        """Insert or update a user account in SQLite database."""
        conn = self._get_connection()
        now_iso = datetime.now(timezone.utc).isoformat()
        
        with conn:
            cursor = conn.cursor()
            cursor.execute("SELECT user_id, created_at FROM users WHERE user_id = ?;", (user_id,))
            row = cursor.fetchone()

            if row:
                cursor.execute("""
                    UPDATE users
                    SET full_name = ?,
                        phone_number = ?,
                        email = ?,
                        emergency_notes = ?,
                        preferred_language = ?,
                        updated_at = ?
                    WHERE user_id = ?;
                """, (full_name, phone_number, email, emergency_notes, preferred_language, now_iso, user_id))
                created_at = row["created_at"]
            else:
                cursor.execute("""
                    INSERT INTO users (user_id, full_name, phone_number, email, emergency_notes, preferred_language, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?);
                """, (user_id, full_name, phone_number, email, emergency_notes, preferred_language, now_iso, now_iso))
                created_at = now_iso

        return {
            "user_id": user_id,
            "full_name": full_name,
            "phone_number": phone_number,
            "email": email,
            "emergency_notes": emergency_notes,
            "preferred_language": preferred_language,
            "created_at": created_at,
            "updated_at": now_iso
        }

    def get_user_by_id(self, user_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve user profile by user_id."""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT user_id, full_name, phone_number, email, emergency_notes, preferred_language, created_at, updated_at
            FROM users WHERE user_id = ?;
        """, (user_id,))
        row = cursor.fetchone()
        if not row:
            return None
        return dict(row)

    def get_user_by_phone(self, phone: str) -> Optional[Dict[str, Any]]:
        """Retrieve user profile by phone number."""
        clean_phone = phone.replace(" ", "").replace("-", "")
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT user_id, full_name, phone_number, email, emergency_notes, preferred_language, created_at, updated_at
            FROM users WHERE phone_number = ? OR phone_number LIKE ?;
        """, (clean_phone, f"%{clean_phone.takeLast(10) if len(clean_phone) >= 10 else clean_phone}%"))
        row = cursor.fetchone()
        if not row:
            return None
        return dict(row)

    def list_users(self, limit: int = 50) -> List[Dict[str, Any]]:
        """List all registered users."""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT user_id, full_name, phone_number, email, emergency_notes, preferred_language, created_at, updated_at
            FROM users ORDER BY updated_at DESC LIMIT ?;
        """, (limit,))
        return [dict(row) for row in cursor.fetchall()]

    def log_emergency_event(
        self,
        event_id: str,
        user_id: Optional[str],
        user_name: Optional[str],
        contact_name: Optional[str],
        contact_number: Optional[str],
        latitude: Optional[float],
        longitude: Optional[float],
        address: Optional[str],
        status: str
    ):
        """Record an emergency event in persistent database history."""
        conn = self._get_connection()
        now_iso = datetime.now(timezone.utc).isoformat()
        with conn:
            conn.execute("""
                INSERT INTO emergency_history (
                    event_id, user_id, user_name, contact_name, contact_number,
                    latitude, longitude, address, status, timestamp
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """, (event_id, user_id, user_name, contact_name, contact_number, latitude, longitude, address, status, now_iso))


def get_db() -> DatabaseManager:
    return DatabaseManager()
