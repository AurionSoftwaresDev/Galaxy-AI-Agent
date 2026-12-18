"""Read-only search over locally saved chat sessions."""

import json
import re
import sqlite3

from source.config.databasePaths import CHAT_STORE_PATH
from source.config.toolConfigurations.conversationHistoryConfig import (
    CONVERSATION_HISTORY_MAX_LIMIT,
    CONVERSATION_HISTORY_MAX_QUERY_CHARACTERS,
    CONVERSATION_HISTORY_SNIPPET_CHARACTERS,
)
from source.utils.logger import logger

_SECRET_PATTERNS = (
    re.compile(r"(?i)\b(api[_ -]?key|access[_ -]?token|password|passwd|secret)\s*[:=]\s*\S+"),
    re.compile(r"\b[A-Za-z0-9_-]{32,}\b"),
)


def _redact_sensitive_text(text : str) -> str:
    
    for pattern in _SECRET_PATTERNS:
        
        text = pattern.sub(r"\1=[REDACTED]" if pattern.groups else "[REDACTED]", text)
    
    return text


def _safe_snippet(content : str, query : str) -> str:
    
    normalized = " ".join(content.split())
    
    start = normalized.casefold().find(query.casefold())
    
    start = max(start, 0)
    
    start = max(0, start - CONVERSATION_HISTORY_SNIPPET_CHARACTERS // 3)
    
    snippet = normalized[start:start + CONVERSATION_HISTORY_SNIPPET_CHARACTERS]
    
    snippet = _redact_sensitive_text(snippet)
    
    if start > 0:
        
        snippet = "…" + snippet
    
    if start + CONVERSATION_HISTORY_SNIPPET_CHARACTERS < len(normalized):
        
        snippet += "…"
    
    return snippet


def searchConversationHistory(query : str, limit : int = 10) -> str:
    
    """Find matching saved messages without changing chat history."""

    normalized_query = " ".join(query.split())
    
    if not normalized_query:
        
        return json.dumps({"success" : False, "status" : "empty_query"})
    
    if len(normalized_query) > CONVERSATION_HISTORY_MAX_QUERY_CHARACTERS:
        
        return json.dumps(
            {
                "success" : False,
                "status" : "query_too_long",
                "maximum_characters" : CONVERSATION_HISTORY_MAX_QUERY_CHARACTERS,
            }
        )

    bounded_limit = max(1, min(int(limit), CONVERSATION_HISTORY_MAX_LIMIT))
    
    if not CHAT_STORE_PATH.is_file():
        
        return json.dumps({"success" : True, "status" : "no_history", "results" : []})

    escaped_query = normalized_query.replace("!", "!!").replace("%", "!%").replace("_", "!_")
    
    like_query = f"%{escaped_query}%"
    
    connection : sqlite3.Connection | None = None

    try:
        
        database_uri = f"{CHAT_STORE_PATH.resolve().as_uri()}?mode=ro"
        
        connection = sqlite3.connect(database_uri, uri = True, timeout = 5)
        
        connection.row_factory = sqlite3.Row
        
        connection.execute("PRAGMA query_only = ON")
        
        rows = connection.execute(
            """
            SELECT c.id AS chat_id, c.title, m.role, m.created_at, m.content
            FROM messages AS m
            JOIN chats AS c ON c.id = m.chat_id
            WHERE c.title LIKE ? ESCAPE '!' COLLATE NOCASE
               OR m.content LIKE ? ESCAPE '!' COLLATE NOCASE
            ORDER BY m.created_at DESC, m.id DESC
            LIMIT ?
            """,
            (like_query,
             like_query,
             bounded_limit),
        ).fetchall()

        results = [
            {
                "chat_id" : int(row["chat_id"]),
                "title" : _redact_sensitive_text(str(row["title"]))[:160],
                "role" : str(row["role"]),
                "created_at" : str(row["created_at"]),
                "snippet" : _safe_snippet(str(row["content"]),
                                         normalized_query),
            } for row in rows
        ]
        
        return json.dumps(
            {
                "success" : True,
                "status" : "matches_found" if results else "no_matches",
                "result_count" : len(results),
                "results" : results,
            },
            ensure_ascii = False,
            indent = 2,
        )
    
    except sqlite3.Error as error:
        
        logger.exception("Conversation history search failed")
        
        return json.dumps(
            {
                "success" : False,
                "status" : "history_search_failed",
                "error" : type(error).__name__,
            }
        )
    
    except Exception as error:
        
        logger.exception("Unexpected conversation history search failure")
        
        return json.dumps(
            {
                "success" : False,
                "status" : "unexpected_error",
                "error" : type(error).__name__,
            }
        )
    
    finally:
        
        if connection is not None:
            
            connection.close()
