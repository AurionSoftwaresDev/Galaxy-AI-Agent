"""Local SQLite-backed personal task list, separate from scheduled workflows."""

import json
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import date, datetime, timezone

from source.config.databasePaths import PERSONAL_TASKS_PATH
from source.config.toolConfigurations.personalTaskConfig import (
    PERSONAL_TASKS_BUSY_TIMEOUT_MS,
    PERSONAL_TASKS_MAX_LIST_LIMIT,
    PERSONAL_TASKS_MAX_NOTES_LENGTH,
    PERSONAL_TASKS_MAX_TITLE_LENGTH,
)
from source.utils.logger import logger


def _connect() -> sqlite3.Connection:
    
    PERSONAL_TASKS_PATH.parent.mkdir(
        parents = True,
        exist_ok = True,
    )
    
    connection = sqlite3.connect(
        PERSONAL_TASKS_PATH,
        timeout = 5,
    )
    
    connection.row_factory = sqlite3.Row
    
    connection.execute(
        f"PRAGMA busy_timeout = {PERSONAL_TASKS_BUSY_TIMEOUT_MS}",
    )
    
    return connection


@contextmanager
def _database() -> Iterator[sqlite3.Connection]:
    
    connection = _connect()
    
    try:
        
        yield connection
        
        connection.commit()
    
    except Exception:
        
        connection.rollback()
        
        raise
    
    finally:
        
        connection.close()


def _initialize(
    connection : sqlite3.Connection,
) -> None:
    
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS personal_tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            notes TEXT NOT NULL DEFAULT '',
            due_date TEXT NOT NULL DEFAULT '',
            priority TEXT NOT NULL DEFAULT 'normal'
                CHECK (priority IN ('high', 'normal', 'low')),
            completed INTEGER NOT NULL DEFAULT 0 CHECK (completed IN (0, 1)),
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            completed_at TEXT NOT NULL DEFAULT ''
        )
        """,
    )
    
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_personal_tasks_status_due "
                       "ON personal_tasks(completed, due_date, priority)",
    )


def _json(
    success : bool,
    status : str,
    **data,
) -> str:
    
    return json.dumps(
        {
            "success" : success,
            "status" : status,
            **data,
        },
        ensure_ascii = False,
        indent = 2,
    )


def _parse_due_date(
    value : str,
) -> str:
    
    raw = value.strip()
    
    if not raw:
        
        return ""
    
    try:
        
        if "T" not in raw and " " not in raw:
            
            return date.fromisoformat(
                raw,
            ).isoformat()
        
        parsed = datetime.fromisoformat(
            raw.replace(
                "Z",
                "+00:00",
            ),
        )
        
        return parsed.isoformat(
            timespec = "minutes",
        )
    
    except ValueError as error:
        
        raise ValueError(
            "Due date must be an ISO date (YYYY-MM-DD) or ISO date-time.",
        ) from error


def _task(
    row : sqlite3.Row | None,
) -> dict | None:
    
    if row is None:
        
        return None
    
    result = dict(
        row,
    )
    
    result["completed"] = bool(
        result["completed"],
    )
    
    result["due_state"] = _due_state(
        result["due_date"],
    )
    
    return result


def _due_state(
    value : str,
) -> str:
    
    if not value:
        
        return "none"
    
    try:
        
        if "T" not in value and " " not in value:
            
            due_day = date.fromisoformat(
                value,
            )
            
            today = date.today()
            
            return "overdue" if due_day < today else "today" if due_day == today else "upcoming"
        
        due_at = datetime.fromisoformat(
            value.replace(
                "Z",
                "+00:00",
            ),
        )
        
        now = datetime.now(
            due_at.tzinfo,
        ) if due_at.tzinfo else datetime.now()
        
        return "overdue" if due_at < now else "today" if due_at.date() == now.date() else "upcoming"
    
    except ValueError:
        
        return "none"


def get_personal_task(
    task_id : int,
) -> dict | None:
    
    with _database() as connection:
        
        _initialize(
            connection,
        )
        
        return _task(
            connection.execute(
                "SELECT * FROM personal_tasks WHERE id = ?",
                (task_id, ),
            ).fetchone(),
        )


def create_personal_task(
    title : str,
    notes : str = "",
    due_date : str = "",
    priority : str = "normal",
) -> str:
    
    clean_title = " ".join(
        title.split(),
    )
    
    clean_notes = notes.strip()
    
    if not clean_title:
        
        return _json(
            False,
            "invalid_title",
            error = "Task title cannot be empty.",
        )
    
    if len(
        clean_title,
    ) > PERSONAL_TASKS_MAX_TITLE_LENGTH or len(
        clean_notes,
    ) > PERSONAL_TASKS_MAX_NOTES_LENGTH:
        
        return _json(
            False,
            "text_too_long",
            error = "Task title or notes exceed the allowed length.",
        )
    
    if priority not in {
        "high",
        "normal",
        "low",
    }:
        
        return _json(
            False,
            "invalid_priority",
            error = "Priority must be high, normal, or low.",
        )
    
    try:
        
        due = _parse_due_date(
            due_date,
        )
        
        now = datetime.now(
            timezone.utc,
        ).isoformat(
            timespec = "seconds",
        )
        
        with _database() as connection:
            
            _initialize(
                connection,
            )
            
            cursor = connection.execute(
                "INSERT INTO personal_tasks(title, notes, due_date, priority, created_at, updated_at) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (clean_title, clean_notes, due, priority, now, now),
            )
            
            created = _task(
                connection.execute(
                    "SELECT * FROM personal_tasks WHERE id = ?",
                    (cursor.lastrowid, ),
                ).fetchone(),
            )
        
        return _json(
            True,
            "created",
            task = created,
        )
    
    except (OSError, sqlite3.Error, ValueError) as error:
        
        logger.exception(
            "Could not create personal task",
        )
        
        return _json(
            False,
            "create_failed",
            error = str(
                error,
            ),
        )


def list_personal_tasks(
    status : str = "open",
    search : str = "",
    limit : int = 20,
) -> str:
    
    if status not in {
        "open",
        "completed",
        "all",
    }:
        
        return _json(
            False,
            "invalid_status",
            error = "Status must be open, completed, or all.",
        )
    
    if not 1 <= limit <= PERSONAL_TASKS_MAX_LIST_LIMIT:
        
        return _json(
            False,
            "invalid_limit",
            error = f"Limit must be between 1 and {PERSONAL_TASKS_MAX_LIST_LIMIT}.",
        )
    
    query = search.strip()
    
    filters : list[str] = []
    
    values : list[object] = []
    
    if status == "open":
        
        filters.append(
            "completed = 0",
        )
    
    elif status == "completed":
        
        filters.append(
            "completed = 1",
        )
    
    if query:
        
        filters.append(
            "instr(lower(title || ' ' || notes), lower(?)) > 0",
        )
        
        values.append(
            query,
        )
    
    where = f"WHERE {' AND '.join(filters)}" if filters else ""
    
    try:
        
        with _database() as connection:
            
            _initialize(
                connection,
            )
            
            rows = connection.execute(
                f"SELECT * FROM personal_tasks {where} "
                "ORDER BY completed ASC, CASE WHEN due_date = '' THEN 1 ELSE 0 END, "
                "due_date ASC, CASE priority WHEN 'high' THEN 0 WHEN 'normal' THEN 1 ELSE 2 END, "
                "created_at DESC LIMIT ?",
                (*values, limit),
            ).fetchall()
        
        tasks = [_task(
            row,
        ) for row in rows]
        
        return _json(
            True,
            "listed",
            tasks = tasks,
            count = len(
                tasks,
            ),
            status = status,
        )
    
    except (OSError, sqlite3.Error) as error:
        
        logger.exception(
            "Could not list personal tasks",
        )
        
        return _json(
            False,
            "list_failed",
            error = str(
                error,
            ),
        )


def update_personal_task(
    task_id : int,
    title : str | None = None,
    notes : str | None = None,
    due_date : str | None = None,
    priority : str | None = None,
) -> str:
    
    updates : dict[
        str,
        object
    ] = {}
    
    if title is not None:
        
        clean_title = " ".join(
            title.split(),
        )
        
        if not clean_title or len(
            clean_title,
        ) > PERSONAL_TASKS_MAX_TITLE_LENGTH:
            
            return _json(
                False,
                "invalid_title",
                error = "Task title must contain 1 to 200 characters.",
            )
        
        updates["title"] = clean_title
    
    if notes is not None:
        
        clean_notes = notes.strip()
        
        if len(
            clean_notes,
        ) > PERSONAL_TASKS_MAX_NOTES_LENGTH:
            
            return _json(
                False,
                "notes_too_long",
                error = "Task notes exceed 1,000 characters.",
            )
        
        updates["notes"] = clean_notes
    
    if due_date is not None:
        
        try:
            
            updates["due_date"] = _parse_due_date(
                due_date,
            )
        
        except ValueError as error:
            
            return _json(
                False,
                "invalid_due_date",
                error = str(
                    error,
                ),
            )
    
    if priority is not None:
        
        if priority not in {
            "high",
            "normal",
            "low",
        }:
            
            return _json(
                False,
                "invalid_priority",
                error = "Priority must be high, normal, or low.",
            )
        
        updates["priority"] = priority
    
    if not updates:
        
        return _json(
            False,
            "no_changes",
            error = "Provide at least one field to update.",
        )
    
    updates["updated_at"] = datetime.now(
        timezone.utc,
    ).isoformat(
        timespec = "seconds",
    )
    
    assignments = ", ".join(f"{name} = ?" for name in updates)
    
    try:
        
        with _database() as connection:
            
            _initialize(
                connection,
            )
            
            cursor = connection.execute(
                f"UPDATE personal_tasks SET {assignments} WHERE id = ?",
                (*updates.values(), task_id),
            )
            
            if cursor.rowcount == 0:
                
                return _json(
                    False,
                    "not_found",
                    task_id = task_id,
                )
            
            updated = _task(
                connection.execute(
                    "SELECT * FROM personal_tasks WHERE id = ?",
                    (task_id, ),
                ).fetchone(),
            )
        
        return _json(
            True,
            "updated",
            task = updated,
        )
    
    except (OSError, sqlite3.Error) as error:
        
        logger.exception(
            "Could not update personal task",
        )
        
        return _json(
            False,
            "update_failed",
            error = str(
                error,
            ),
        )


def set_personal_task_status(
    task_id : int,
    completed : bool = True,
) -> str:
    
    now = datetime.now(
        timezone.utc,
    ).isoformat(
        timespec = "seconds",
    )
    
    try:
        
        with _database() as connection:
            
            _initialize(
                connection,
            )
            
            cursor = connection.execute(
                "UPDATE personal_tasks SET completed = ?, completed_at = ?, updated_at = ? WHERE id = ?",
                (int(
                    completed,
                ), now if completed else "", now, task_id),
            )
            
            if cursor.rowcount == 0:
                
                return _json(
                    False,
                    "not_found",
                    task_id = task_id,
                )
            
            updated = _task(
                connection.execute(
                    "SELECT * FROM personal_tasks WHERE id = ?",
                    (task_id, ),
                ).fetchone(),
            )
        
        return _json(
            True,
            "completed" if completed else "reopened",
            task = updated,
        )
    
    except (OSError, sqlite3.Error) as error:
        
        logger.exception(
            "Could not change personal task status",
        )
        
        return _json(
            False,
            "status_change_failed",
            error = str(
                error,
            ),
        )


def delete_personal_task(
    task_id : int,
) -> str:
    
    try:
        
        with _database() as connection:
            
            _initialize(
                connection,
            )
            
            cursor = connection.execute(
                "DELETE FROM personal_tasks WHERE id = ?",
                (task_id, ),
            )
            
            deleted = cursor.rowcount > 0
        
        if not deleted:
            
            return _json(
                False,
                "not_found",
                task_id = task_id,
            )
        
        return _json(
            True,
            "deleted",
            task_id = task_id,
        )
    
    except (OSError, sqlite3.Error) as error:
        
        logger.exception(
            "Could not delete personal task",
        )
        
        return _json(
            False,
            "delete_failed",
            error = str(
                error,
            ),
        )
