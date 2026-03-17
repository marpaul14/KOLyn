"""SQLite database for storing creators, conversations, and team knowledge."""

import json
import sqlite3
from datetime import datetime
from pathlib import Path


class Database:
    """Simple SQLite database for KOLyn data persistence."""

    def __init__(self, db_path: str = "./kolyn.db"):
        self.db_path = db_path
        self._ensure_dir()
        self.init()

    def _ensure_dir(self):
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def init(self):
        """Create database tables if they don't exist."""
        conn = self._connect()
        try:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS creators (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    platform TEXT NOT NULL,
                    handle TEXT NOT NULL,
                    name TEXT,
                    bio TEXT,
                    follower_count INTEGER,
                    engagement_rate REAL,
                    niche TEXT,
                    content_style TEXT,
                    profile_url TEXT,
                    avatar_url TEXT,
                    raw_data TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(platform, handle)
                );

                CREATE TABLE IF NOT EXISTS conversations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    slack_user_id TEXT NOT NULL,
                    slack_channel_id TEXT,
                    user_message TEXT NOT NULL,
                    assistant_response TEXT NOT NULL,
                    command TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                );

                CREATE TABLE IF NOT EXISTS team_knowledge (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    category TEXT NOT NULL,
                    insight TEXT NOT NULL,
                    source TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                );

                CREATE TABLE IF NOT EXISTS scrape_jobs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    platform TEXT NOT NULL,
                    query TEXT NOT NULL,
                    status TEXT DEFAULT 'pending',
                    results_count INTEGER DEFAULT 0,
                    requested_by TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    completed_at TEXT
                );
            """)
            conn.commit()
        finally:
            conn.close()

    # --- Creator operations ---

    def save_creator(self, creator: dict) -> int:
        """Save or update a creator record. Returns the creator ID."""
        conn = self._connect()
        try:
            conn.execute(
                """
                INSERT INTO creators (platform, handle, name, bio, follower_count,
                    engagement_rate, niche, content_style, profile_url, avatar_url, raw_data)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(platform, handle) DO UPDATE SET
                    name=excluded.name,
                    bio=excluded.bio,
                    follower_count=excluded.follower_count,
                    engagement_rate=excluded.engagement_rate,
                    niche=excluded.niche,
                    content_style=excluded.content_style,
                    profile_url=excluded.profile_url,
                    avatar_url=excluded.avatar_url,
                    raw_data=excluded.raw_data,
                    updated_at=CURRENT_TIMESTAMP
                """,
                (
                    creator["platform"],
                    creator["handle"],
                    creator.get("name"),
                    creator.get("bio"),
                    creator.get("follower_count"),
                    creator.get("engagement_rate"),
                    creator.get("niche"),
                    creator.get("content_style"),
                    creator.get("profile_url"),
                    creator.get("avatar_url"),
                    json.dumps(creator.get("raw_data")) if creator.get("raw_data") else None,
                ),
            )
            conn.commit()
            cursor = conn.execute(
                "SELECT id FROM creators WHERE platform=? AND handle=?",
                (creator["platform"], creator["handle"]),
            )
            return cursor.fetchone()["id"]
        finally:
            conn.close()

    def search_creators(self, platform: str = None, niche: str = None, limit: int = 20) -> list[dict]:
        """Search creators by platform and/or niche."""
        conn = self._connect()
        try:
            query = "SELECT * FROM creators WHERE 1=1"
            params = []
            if platform:
                query += " AND platform = ?"
                params.append(platform.lower())
            if niche:
                query += " AND niche LIKE ?"
                params.append(f"%{niche}%")
            query += " ORDER BY follower_count DESC LIMIT ?"
            params.append(limit)
            cursor = conn.execute(query, params)
            return [dict(row) for row in cursor.fetchall()]
        finally:
            conn.close()

    def get_all_creators(self, limit: int = 50) -> list[dict]:
        """Get all stored creators."""
        conn = self._connect()
        try:
            cursor = conn.execute(
                "SELECT * FROM creators ORDER BY updated_at DESC LIMIT ?", (limit,)
            )
            return [dict(row) for row in cursor.fetchall()]
        finally:
            conn.close()

    # --- Conversation operations ---

    def save_conversation(self, slack_user_id: str, user_message: str,
                          assistant_response: str, slack_channel_id: str = None,
                          command: str = None):
        """Save a conversation for progressive learning."""
        conn = self._connect()
        try:
            conn.execute(
                """
                INSERT INTO conversations (slack_user_id, slack_channel_id, user_message,
                    assistant_response, command)
                VALUES (?, ?, ?, ?, ?)
                """,
                (slack_user_id, slack_channel_id, user_message, assistant_response, command),
            )
            conn.commit()
        finally:
            conn.close()

    def get_recent_conversations(self, limit: int = 20) -> list[dict]:
        """Get recent conversations for context."""
        conn = self._connect()
        try:
            cursor = conn.execute(
                "SELECT * FROM conversations ORDER BY created_at DESC LIMIT ?", (limit,)
            )
            return [dict(row) for row in cursor.fetchall()]
        finally:
            conn.close()

    # --- Team knowledge operations ---

    def save_insight(self, category: str, insight: str, source: str = None):
        """Save a team insight or learning."""
        conn = self._connect()
        try:
            conn.execute(
                "INSERT INTO team_knowledge (category, insight, source) VALUES (?, ?, ?)",
                (category, insight, source),
            )
            conn.commit()
        finally:
            conn.close()

    def get_insights(self, category: str = None, limit: int = 20) -> list[dict]:
        """Get team insights, optionally filtered by category."""
        conn = self._connect()
        try:
            if category:
                cursor = conn.execute(
                    "SELECT * FROM team_knowledge WHERE category = ? ORDER BY created_at DESC LIMIT ?",
                    (category, limit),
                )
            else:
                cursor = conn.execute(
                    "SELECT * FROM team_knowledge ORDER BY created_at DESC LIMIT ?", (limit,)
                )
            return [dict(row) for row in cursor.fetchall()]
        finally:
            conn.close()

    # --- Scrape job operations ---

    def create_scrape_job(self, platform: str, query: str, requested_by: str = None) -> int:
        """Create a new scrape job. Returns the job ID."""
        conn = self._connect()
        try:
            cursor = conn.execute(
                "INSERT INTO scrape_jobs (platform, query, requested_by) VALUES (?, ?, ?)",
                (platform, query, requested_by),
            )
            conn.commit()
            return cursor.lastrowid
        finally:
            conn.close()

    def complete_scrape_job(self, job_id: int, results_count: int):
        """Mark a scrape job as completed."""
        conn = self._connect()
        try:
            conn.execute(
                "UPDATE scrape_jobs SET status='completed', results_count=?, completed_at=CURRENT_TIMESTAMP WHERE id=?",
                (results_count, job_id),
            )
            conn.commit()
        finally:
            conn.close()
