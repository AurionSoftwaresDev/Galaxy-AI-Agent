"""Small, local-first long-term memory store backed by SQLite and FTS5."""

import hashlib
import re
import sqlite3
from datetime import UTC, datetime

from source.config.toolConfigurations.personalMemoryConfig import (
    PERSONAL_MEMORY_BUSY_TIMEOUT_MS,
    PERSONAL_MEMORY_MAX_CONTENT_LENGTH,
    PERSONAL_MEMORY_MAX_TAGS,
    PERSONAL_MEMORY_PATH,
    PERSONAL_MEMORY_SECRET_PATTERNS,
)
from source.utils.logger import logger


def _connect() -> sqlite3.Connection:

    PERSONAL_MEMORY_PATH.parent.mkdir(parents = True, exist_ok = True)
    
    connection = sqlite3.connect(PERSONAL_MEMORY_PATH, timeout = 10)
    
    connection.row_factory = sqlite3.Row
    
    connection.execute(f"PRAGMA busy_timeout = {PERSONAL_MEMORY_BUSY_TIMEOUT_MS}")
    
    return connection


def initialize_personal_memory() -> None:
    
    """Create memory tables/indexes lazily; safe to call on each tool use."""
    
    with _connect() as connection:

        connection.execute("""
            CREATE TABLE IF NOT EXISTS memories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                content TEXT NOT NULL,
                category TEXT NOT NULL DEFAULT 'general',
                tags TEXT NOT NULL DEFAULT '',
                content_hash TEXT NOT NULL UNIQUE,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)
        
        connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_memories_updated ON memories(updated_at DESC)")
        
        try:

            connection.execute("""
                CREATE VIRTUAL TABLE IF NOT EXISTS memories_fts
                USING fts5(content, category, tags, tokenize='unicode61')
            """)
        except sqlite3.OperationalError as error:

            logger.info(
                "FTS5 unavailable for personal memory; LIKE search fallback enabled: %s",
                error,
            )


def _normalize_category(category : str) -> str:

    normalized = re.sub(r"[^a-z0-9_-]+", "_", category.strip().lower())[:40]
    
    return normalized or "general"


def _clean_tags(tags : list[str] | None) -> list[str]:

    if not tags:

        return []

    cleaned = []
    
    for tag in tags[:PERSONAL_MEMORY_MAX_TAGS]:

        normalized = re.sub(r"\s+", " ", str(tag)).strip()[:40]
        
        if normalized and normalized.casefold() not in {item.casefold() for item in cleaned}:

            cleaned.append(normalized)

    return cleaned


def _reject_secrets(content : str) -> None:

    if any(pattern.search(content) for pattern in PERSONAL_MEMORY_SECRET_PATTERNS):

        raise ValueError("This looks like a credential or secret. It was not saved to memory.")


def remember(content : str, category : str = "general", tags : list[str] | None = None) -> dict:

    text = " ".join(content.split())
    
    if not text:

        raise ValueError("Memory content cannot be empty.")

    if len(text) > PERSONAL_MEMORY_MAX_CONTENT_LENGTH:

        raise ValueError(
            f"Memory content must be {PERSONAL_MEMORY_MAX_CONTENT_LENGTH} characters or fewer."
        )

    _reject_secrets(text)
    
    normalized_category = _normalize_category(category)
    
    normalized_tags = _clean_tags(tags)
    
    tag_text = ",".join(normalized_tags)
    
    content_hash = hashlib.sha256(
        f"{normalized_category}\0{text.casefold()}".encode()).hexdigest()
    
    now = datetime.now(UTC).isoformat(timespec = "seconds")
    
    initialize_personal_memory()
    
    with _connect() as connection:

        existing = connection.execute("SELECT id FROM memories WHERE content_hash = ?",
                                      (content_hash,
                                       )).fetchone()
        
        if existing:

            memory_id = int(existing["id"])
            
            connection.execute(
                "UPDATE memories SET content=?, tags=?, updated_at=? WHERE id=?",
                (text,
                 tag_text,
                 now,
                 memory_id),
            )
            
            try:

                connection.execute("DELETE FROM memories_fts WHERE rowid = ?", (memory_id, ))
                
                connection.execute(
                    "INSERT INTO memories_fts(rowid, content, category, tags) VALUES (?, ?, ?, ?)",
                    (memory_id,
                     text,
                     normalized_category,
                     tag_text),
                )
            except sqlite3.OperationalError:

                pass

            return {
                "id" : memory_id,
                "status" : "updated",
                "category" : normalized_category,
            }

        cursor = connection.execute(
            """
            INSERT INTO memories(content, category, tags, content_hash, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?)
        """,
            (text,
             normalized_category,
             tag_text,
             content_hash,
             now,
             now),
        )
        
        memory_id = int(cursor.lastrowid)
        
        try:

            connection.execute(
                "INSERT INTO memories_fts(rowid, content, category, tags) VALUES (?, ?, ?, ?)",
                (memory_id,
                 text,
                 normalized_category,
                 tag_text),
            )
        except sqlite3.OperationalError:

            pass

    return {"id" : memory_id, "status" : "saved", "category" : normalized_category}


def search(query : str, limit : int = 8) -> list[dict]:

    query = " ".join(query.split())[:300]
    
    if not query:

        return []

    limit = max(1, min(int(limit), 20))
    
    initialize_personal_memory()
    
    words = re.findall(r"[\w-]+", query, flags = re.UNICODE)
    
    match_query = " AND ".join('"' + word.replace('"', '""') + '"' for word in words[:12])
    
    with _connect() as connection:

        if match_query:

            try:

                rows = connection.execute(
                    """
                    SELECT m.id, m.content, m.category, m.tags, m.updated_at
                    FROM memories_fts f JOIN memories m ON m.id = f.rowid
                    WHERE memories_fts MATCH ? ORDER BY rank LIMIT ?
                """,
                    (match_query,
                     limit),
                ).fetchall()
                
                return [_row_to_dict(row) for row in rows]
            except sqlite3.OperationalError:

                pass

        like = f"%{query}%"
        
        rows = connection.execute(
            """
            SELECT id, content, category, tags, updated_at FROM memories
            WHERE content LIKE ? OR category LIKE ? OR tags LIKE ?
            ORDER BY updated_at DESC LIMIT ?
        """,
            (like,
             like,
             like,
             limit),
        ).fetchall()

    return [_row_to_dict(row) for row in rows]


def recent(limit : int = 10) -> list[dict]:

    limit = max(1, min(int(limit), 30))
    
    initialize_personal_memory()
    
    with _connect() as connection:

        rows = connection.execute(
            """
            SELECT id, content, category, tags, updated_at FROM memories
            ORDER BY updated_at DESC LIMIT ?
        """,
            (limit,
             ),
        ).fetchall()

    return [_row_to_dict(row) for row in rows]


def forget(memory_id : int) -> bool:

    if memory_id <= 0:

        return False

    initialize_personal_memory()
    
    with _connect() as connection:

        try:

            connection.execute("DELETE FROM memories_fts WHERE rowid = ?", (memory_id, ))

        except sqlite3.OperationalError:

            pass

        cursor = connection.execute("DELETE FROM memories WHERE id = ?", (memory_id, ))
        
        return cursor.rowcount > 0


def _row_to_dict(row : sqlite3.Row) -> dict:

    return {
        "id" : int(row["id"]),
        "content" : row["content"],
        "category" : row["category"],
        "tags" : [tag for tag in row["tags"].split(",") if tag],
        "updated_at" : row["updated_at"],
    }
