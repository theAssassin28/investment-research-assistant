"""SQLite database connection manager."""

import logging
import os
from pathlib import Path
from typing import Any, Optional

import aiosqlite

logger = logging.getLogger(__name__)

DB_DIR = Path(__file__).parent.parent / "db"
DB_PATH = DB_DIR / "memory.db"
SCHEMA_PATH = Path(__file__).parent / "schema.sql"


class Database:
    """Async SQLite wrapper for the memory system."""

    def __init__(self, db_path: str | Path | None = None):
        self._db_path = Path(db_path) if db_path else DB_PATH
        self._connection: Optional[aiosqlite.Connection] = None

    async def init(self) -> None:
        """Initialize database: create directories, tables, indexes."""
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        self._connection = await aiosqlite.connect(str(self._db_path))
        self._connection.row_factory = aiosqlite.Row

        # Read and execute schema
        schema_sql = SCHEMA_PATH.read_text()
        await self._connection.executescript(schema_sql)
        await self._connection.commit()
        logger.info(f"Database initialized at {self._db_path}")

    async def close(self) -> None:
        """Close the database connection."""
        if self._connection:
            await self._connection.close()
            self._connection = None

    async def execute(self, sql: str, params: tuple = ()) -> aiosqlite.Cursor:
        """Execute a SQL statement."""
        if not self._connection:
            raise RuntimeError("Database not initialized. Call init() first.")
        cursor = await self._connection.execute(sql, params)
        await self._connection.commit()
        return cursor

    async def fetch_all(self, sql: str, params: tuple = ()) -> list[dict]:
        """Execute a query and return all rows as dicts."""
        if not self._connection:
            raise RuntimeError("Database not initialized. Call init() first.")
        cursor = await self._connection.execute(sql, params)
        rows = await cursor.fetchall()
        return [dict(row) for row in rows]

    async def fetch_one(self, sql: str, params: tuple = ()) -> Optional[dict]:
        """Execute a query and return one row as dict."""
        if not self._connection:
            raise RuntimeError("Database not initialized. Call init() first.")
        cursor = await self._connection.execute(sql, params)
        row = await cursor.fetchone()
        return dict(row) if row else None
