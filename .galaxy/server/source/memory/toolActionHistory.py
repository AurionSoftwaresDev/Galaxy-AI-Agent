"""Bounded, local, redacted audit records for LangChain tool calls."""

import json
import re
import sqlite3
from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import uuid4

from source.config.toolConfigurations.actionHistoryConfig import (
    ACTION_HISTORY_BUSY_TIMEOUT_MS,
    ACTION_HISTORY_MAX_ARGUMENT_CHARS,
    ACTION_HISTORY_MAX_RECORDS,
    ACTION_HISTORY_MAX_REVERSIBLE_MOVES,
    ACTION_HISTORY_PATH,
    ACTION_HISTORY_REVERSIBLE_MOVE_TTL_DAYS,
    ACTION_HISTORY_SENSITIVE_KEYS,
)

_SECRET_PATTERN = re.compile(
    pattern = r"(?i)(bearer\s+)[A-Za-z0-9._~+/=-]+|([A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{10,})",
)


def _connect() -> sqlite3.Connection:

    ACTION_HISTORY_PATH.parent.mkdir(
        parents = True,
        exist_ok = True,
    )

    connection = sqlite3.connect(
        database = ACTION_HISTORY_PATH,
        timeout = 5,
    )

    connection.row_factory = sqlite3.Row

    connection.execute(f"PRAGMA busy_timeout = {ACTION_HISTORY_BUSY_TIMEOUT_MS}", )

    return connection


def _redact(value : Any, key : str = "") -> Any:

    normalized = key.casefold().replace(
        "-",
        "_",
    )

    if any(sensitive in normalized for sensitive in ACTION_HISTORY_SENSITIVE_KEYS):

        return "[redacted]"

    if isinstance(
        value,
        dict,
    ):

        return {
            str(object = child_key,
                ): _redact(
                value = child_value,
                key = str(object = child_key,
                        ),
            )
            for child_key, child_value in value.items()
        }

    if isinstance(
        value,
        (list,
         tuple),
    ):

        return [_redact(value = item, ) for item in value[:50]]

    if isinstance(
        value,
        str,
    ):

        value = _SECRET_PATTERN.sub(
            repl = "[redacted]",
            string = value,
        )

        return value[:500] + ("…" if len(value, ) > 500 else "")

    if value is None or isinstance(
        value,
        (int,
         float,
         bool),
    ):

        return value

    return str(value, )[:200]


def _initialize(connection : sqlite3.Connection) -> None:

    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS tool_action_history (
            id TEXT PRIMARY KEY,
            tool_name TEXT NOT NULL,
            arguments_json TEXT NOT NULL,
            status TEXT NOT NULL,
            started_at TEXT NOT NULL,
            duration_ms INTEGER NOT NULL,
            error_summary TEXT NOT NULL DEFAULT ''
        )
    """,
    )

    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_tool_action_history_started ON tool_action_history(started_at DESC)",
    )

    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS reversible_file_moves (
            token TEXT PRIMARY KEY,
            original_path TEXT NOT NULL,
            moved_path TEXT NOT NULL,
            item_type TEXT NOT NULL,
            created_at TEXT NOT NULL,
            expires_at TEXT NOT NULL,
            status TEXT NOT NULL CHECK (status IN ('available', 'undoing', 'undone', 'expired'))
        )
        """,
    )


def record_tool_action(
    tool_name : str,
    arguments : Any,
    status : str,
    started_at : str,
    duration_ms : int,
    error_summary : str = "",
) -> None:

    safe_arguments = json.dumps(
        obj = _redact(value = arguments,
                    ),
        ensure_ascii = False,
        default = str,
    )

    if (len(safe_arguments, ) > ACTION_HISTORY_MAX_ARGUMENT_CHARS):

        safe_arguments = (safe_arguments[:ACTION_HISTORY_MAX_ARGUMENT_CHARS] + "… [truncated]")

    with _connect() as connection:

        _initialize(connection, )

        connection.execute(
            "INSERT INTO tool_action_history(id, tool_name, arguments_json, status, started_at, duration_ms, error_summary) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                uuid4().hex,
                tool_name[:100],
                safe_arguments,
                status[:30],
                started_at,
                max(
                    0,
                    int(duration_ms,
                        ),
                ),
                error_summary[:300],
            ),
        )

        connection.execute(
            "DELETE FROM tool_action_history WHERE id IN (SELECT id FROM tool_action_history ORDER BY started_at DESC LIMIT -1 OFFSET ?)",
            (ACTION_HISTORY_MAX_RECORDS,
             ),
        )


def list_tool_actions(limit : int = 20, tool_name : str | None = None) -> str:

    try:

        limit = max(1, min(int(limit), 100))
        
        with _connect() as connection:
            
            _initialize(connection)
            
            if tool_name:
                
                rows = connection.execute(
                    "SELECT * FROM tool_action_history WHERE tool_name = ? ORDER BY started_at DESC LIMIT ?",
                    (tool_name,
                     limit),
                ).fetchall()
            
            else:
                
                rows = connection.execute(
                    "SELECT * FROM tool_action_history ORDER BY started_at DESC LIMIT ?",
                    (limit,
                     ),
                ).fetchall()

        return json.dumps(
            {
                "success" : True,
                "actions" : [dict(row) for row in rows]
            },
            ensure_ascii = False,
            indent = 2,
        )
    
    except Exception as exception:
        
        return json.dumps(
            {
                "success" : False,
                "status" : "storage_error",
                "error" : type(exception).__name__,
            }
        )


def record_reversible_file_move(original_path : str, moved_path : str, item_type : str) -> str:

    token = uuid4().hex
    
    now = datetime.now(timezone.utc)
    
    expires = now + timedelta(days = ACTION_HISTORY_REVERSIBLE_MOVE_TTL_DAYS)
    
    with _connect() as connection:
        
        _initialize(connection)
        
        connection.execute(
            "INSERT INTO reversible_file_moves(token, original_path, moved_path, item_type, created_at, expires_at, status) VALUES (?, ?, ?, ?, ?, ?, 'available')",
            (
                token,
                original_path,
                moved_path,
                item_type,
                now.isoformat(timespec = "seconds"),
                expires.isoformat(timespec = "seconds"),
            ),
        )
        
        connection.execute(
            "DELETE FROM reversible_file_moves WHERE token IN (SELECT token FROM reversible_file_moves ORDER BY created_at DESC LIMIT -1 OFFSET ?)",
            (ACTION_HISTORY_MAX_REVERSIBLE_MOVES,
             ),
        )
    
    return token


def get_reversible_file_move(token : str) -> dict | None:

    now = datetime.now(timezone.utc).isoformat(timespec = "seconds")
    
    with _connect() as connection:
        
        _initialize(connection)
        
        connection.execute(
            "UPDATE reversible_file_moves SET status = 'expired' WHERE status = 'available' AND expires_at <= ?",
            (now,
             ),
        )
        
        row = connection.execute(
            "SELECT * FROM reversible_file_moves WHERE token = ? AND status = 'available'",
            (token,
             ),
        ).fetchone()
        
        return dict(row) if row is not None else None


def claim_reversible_file_move(token : str) -> dict | None:

    now = datetime.now(timezone.utc).isoformat(timespec = "seconds")
    
    with _connect() as connection:
        
        _initialize(connection)
        
        connection.execute("BEGIN IMMEDIATE")
        
        connection.execute(
            "UPDATE reversible_file_moves SET status = 'expired' WHERE status = 'available' AND expires_at <= ?",
            (now,
             ),
        )
        
        cursor = connection.execute(
            "UPDATE reversible_file_moves SET status = 'undoing' WHERE token = ? AND status = 'available' AND expires_at > ?",
            (token,
             now),
        )
        
        if cursor.rowcount != 1:
            
            return None
        
        row = connection.execute(
            "SELECT * FROM reversible_file_moves WHERE token = ?",
            (token,
             ),
        ).fetchone()
        
        return dict(row) if row is not None else None


def finish_reversible_file_move(token : str, undone : bool) -> None:

    status = "undone" if undone else "available"
    
    with _connect() as connection:
        
        _initialize(connection)
        
        connection.execute(
            "UPDATE reversible_file_moves SET status = ? WHERE token = ? AND status = 'undoing'",
            (status,
             token),
        )
