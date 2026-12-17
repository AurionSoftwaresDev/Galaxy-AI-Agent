"""Persistent scheduled workflow definitions and bounded run-history storage."""

import json
import sqlite3
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from source.config.toolConfigurations.scheduledWorkflowConfig import (
    SCHEDULED_WORKFLOW_BUSY_TIMEOUT_MS,
    SCHEDULED_WORKFLOW_MAX_ERROR_CHARS,
    SCHEDULED_WORKFLOW_MAX_LIST_LIMIT,
    SCHEDULED_WORKFLOW_MAX_RESULT_CHARS,
    SCHEDULED_WORKFLOW_MAX_TEXT_LENGTH,
    SCHEDULED_WORKFLOW_RUN_RETENTION_DAYS,
    SCHEDULED_WORKFLOWS_PATH,
)
from source.utils.logger import logger


def _connect() -> sqlite3.Connection:
    
    SCHEDULED_WORKFLOWS_PATH.parent.mkdir(parents = True, exist_ok = True)
    
    connection = sqlite3.connect(SCHEDULED_WORKFLOWS_PATH, timeout = 5)
    
    connection.row_factory = sqlite3.Row
    
    connection.execute("PRAGMA foreign_keys = ON")
    
    connection.execute(f"PRAGMA busy_timeout = {SCHEDULED_WORKFLOW_BUSY_TIMEOUT_MS}")
    
    return connection


def _json(success : bool, status : str, **data) -> str:
    
    return json.dumps({"success" : success, "status" : status, **data}, ensure_ascii = False, indent = 2)


def _initialize(connection : sqlite3.Connection) -> None:
    
    existing = connection.execute(
        "SELECT sql FROM sqlite_master WHERE type = 'table' AND name = 'scheduled_workflows'"
    ).fetchone()
    
    if existing is not None and "'completed'" not in (existing["sql"] or ""):
        
        connection.execute("ALTER TABLE scheduled_workflows RENAME TO scheduled_workflows_legacy")
        
        _create_workflow_table(connection)
        
        connection.execute(
            """
            INSERT INTO scheduled_workflows(id, workflow, run_at, recurrence, status, created_at, updated_at)
            SELECT id, workflow, run_at, recurrence, status, created_at, updated_at
            FROM scheduled_workflows_legacy
        """
        )
        
        connection.execute("DROP TABLE scheduled_workflows_legacy")
    else:
        
        _create_workflow_table(connection)
    
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS scheduled_workflow_runs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            workflow_id INTEGER NOT NULL,
            scheduled_for TEXT NOT NULL,
            started_at TEXT NOT NULL,
            finished_at TEXT,
            status TEXT NOT NULL CHECK (status IN ('running', 'succeeded', 'failed', 'interrupted')),
            result TEXT NOT NULL DEFAULT '',
            error TEXT NOT NULL DEFAULT '',
            attempts INTEGER NOT NULL DEFAULT 1,
            UNIQUE(workflow_id, scheduled_for),
            FOREIGN KEY(workflow_id) REFERENCES scheduled_workflows(id) ON DELETE CASCADE
        )
    """
    )

    workflow_columns = {
        row["name"]
        for row in connection.execute("PRAGMA table_info(scheduled_workflows)").fetchall()
    }

    run_columns = {
        row["name"]
        for row in connection.execute("PRAGMA table_info(scheduled_workflow_runs)").fetchall()
    }

    if "attempts" not in run_columns:
        connection.execute(
            "ALTER TABLE scheduled_workflow_runs ADD COLUMN attempts INTEGER NOT NULL DEFAULT 1"
        )

    if "timezone_name" not in workflow_columns:
        connection.execute(
            "ALTER TABLE scheduled_workflows ADD COLUMN timezone_name TEXT NOT NULL DEFAULT ''"
        )
    
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_scheduled_workflow_runs_workflow ON scheduled_workflow_runs(workflow_id, id DESC)"
    )
    
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_scheduled_workflows_run_at ON scheduled_workflows(status, run_at)"
    )


def _create_workflow_table(connection : sqlite3.Connection) -> None:
    
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS scheduled_workflows (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            workflow TEXT NOT NULL,
            run_at TEXT NOT NULL,
            recurrence TEXT NOT NULL CHECK (recurrence IN ('once', 'daily', 'weekly')),
            timezone_name TEXT NOT NULL DEFAULT '',
            status TEXT NOT NULL CHECK (status IN ('scheduled', 'paused', 'cancelled', 'completed')) DEFAULT 'scheduled',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
    """
    )


def create_scheduled_workflow(
    workflow : str,
    run_at : str,
    recurrence : str = "once",
    timezone_name : str | None = None,
) -> str:
    
    try:
        
        text = " ".join(workflow.split())
        
        if not text or len(text) > SCHEDULED_WORKFLOW_MAX_TEXT_LENGTH:
            
            return _json(
                False,
                "invalid_workflow",
                error = f"Workflow text must be 1-{SCHEDULED_WORKFLOW_MAX_TEXT_LENGTH} characters."
            )
        
        try:
            
            run_time = datetime.fromisoformat(run_at)
        
        except (TypeError, ValueError):
            
            return _json(
                False,
                "invalid_run_at",
                error = "run_at must be a valid ISO 8601 date-time."
            )
        
        if run_time.tzinfo is None or run_time.utcoffset() is None:
            
            return _json(
                success = False,
                status = "timezone_required",
                error = "Include a UTC offset or timezone in run_at."
            )

        if timezone_name:
            try:
                run_time = run_time.astimezone(ZoneInfo(timezone_name))
            except ZoneInfoNotFoundError:
                return _json(
                    False,
                    "invalid_timezone",
                    error = "timezone_name must be a valid IANA timezone."
                )
        
        if run_time.timestamp() <= datetime.now().timestamp():
            
            return _json(
                success = False, 
                status = "run_at_must_be_future", 
                error = "Choose a future date-time."
            )
        
        if recurrence not in {"once", "daily", "weekly"}:
            
            return _json(
                success = False,
                status = "invalid_recurrence",
                error = "recurrence must be once, daily, or weekly."
            )

        now = datetime.now().astimezone().isoformat(timespec = "seconds")
        
        with _connect() as connection:
            
            _initialize(connection)
            
            cursor = connection.execute(
                "INSERT INTO scheduled_workflows(workflow, run_at, recurrence, timezone_name, status, created_at, updated_at) VALUES (?, ?, ?, ?, 'scheduled', ?, ?)",
                (text,
                 run_time.isoformat(timespec = "seconds"),
                 recurrence,
                 timezone_name or "",
                 now,
                 now),
            )
            
            record = dict(
                connection.execute(
                    "SELECT * FROM scheduled_workflows WHERE id = ?",
                    (cursor.lastrowid,
                     )
                ).fetchone()
            )
        
        logger.info("Saved scheduled workflow definition id=%s", record["id"])
        
        return _json(
            success = True, 
            status  = "saved_definition", 
            workflow_definition = record, 
            execution_enabled = True
        )
    
    except Exception as exception:
        
        logger.exception("Failed to save scheduled workflow definition")
        
        return _json(
            success = False, 
            status = "storage_error", 
            error = str(object = exception)    
        )


def list_scheduled_workflows(status : str = "all", limit : int = 20) -> str:
    
    try:
        
        limit = max(1, min(int(limit), SCHEDULED_WORKFLOW_MAX_LIST_LIMIT))
        
        with _connect() as connection:
            
            _initialize(connection)
            
            if status == "all":
                
                rows = connection.execute(
                    "SELECT * FROM scheduled_workflows ORDER BY run_at LIMIT ?",
                    (limit,
                     )
                ).fetchall()

            elif status in {"scheduled", "paused", "cancelled", "completed"}:
                
                rows = connection.execute(
                    "SELECT * FROM scheduled_workflows WHERE status = ? ORDER BY run_at LIMIT ?",
                    (status,
                     limit)
                ).fetchall()

            else:
                
                return _json(
                    success = False,
                    status = "invalid_status",
                    error = "status must be all, scheduled, paused, or cancelled."
                )
        
        return _json(
            success = True, 
            status = "listed", 
            workflows = [dict(row) for row in rows], 
            execution_enabled = True
        )
    
    except Exception as exception:
        
        logger.exception("Failed to list scheduled workflow definitions")
        
        return _json(False, "storage_error", error = str(exception))


def change_scheduled_workflow_status(workflow_id : int, action : str) -> str:
    
    transitions = {
        "pause" : (
            "scheduled",
            "paused"
        ),
        "resume" : (
            "paused",
            "scheduled"
        ),
        "cancel" : (
            (
                "scheduled",
                "paused"
            ),
            "cancelled"
        )
    }
    
    if action not in transitions:
        
        return _json(
            success = False, 
            status = "invalid_action", 
            error = "action must be pause, resume, or cancel."
        )
    
    old_status, new_status = transitions[action]
    
    try:
        
        now = datetime.now().astimezone().isoformat(timespec = "seconds")
        
        with _connect() as connection:
            
            _initialize(connection)
            
            if isinstance(old_status, tuple):
                
                placeholders = ",".join("?" for _ in old_status)
                
                cursor = connection.execute(
                    f"UPDATE scheduled_workflows SET status = ?, updated_at = ? WHERE id = ? AND status IN ({placeholders})",
                    (new_status,
                     now,
                     workflow_id,
                     *old_status),
                )
            else:
                
                cursor = connection.execute(
                    "UPDATE scheduled_workflows SET status = ?, updated_at = ? WHERE id = ? AND status = ?",
                    (new_status,
                     now,
                     workflow_id,
                     old_status),
                )
            
            if cursor.rowcount == 0:
                
                exists = connection.execute(
                    "SELECT status FROM scheduled_workflows WHERE id = ?",
                    (workflow_id,
                     )
                ).fetchone()
                
                return _json(
                    False,
                    "not_found" if exists is None else "invalid_transition",
                    workflow_id = workflow_id,
                    current_status = exists["status"] if exists else None
                )
            
            updated = dict(
                connection.execute(
                    "SELECT * FROM scheduled_workflows WHERE id = ?",
                    (workflow_id,
                     )
                ).fetchone()
            )
        
        return _json(
            success = True, 
            status = "updated", 
            workflow_definition = updated, 
            execution_enabled = True
        )
    
    except Exception as exception:
        
        logger.exception("Failed to update scheduled workflow definition")
        
        return _json(
            success = False, 
            status = "storage_error", 
            error = str(exception)
        )


def claim_due_workflows(now : datetime | None = None) -> list[dict]:
    
    """Atomically claim due definitions and advance or complete their schedules."""
    
    now = now or datetime.now(tz = timezone.utc)
    
    now = now.astimezone(tz = timezone.utc)
    
    now_text = now.isoformat(timespec = "seconds")
    
    claimed : list[dict] = []
    
    with _connect() as connection:
        
        _initialize(connection)
        
        connection.commit()
        
        connection.execute("BEGIN IMMEDIATE")
        
        candidates = connection.execute(
            "SELECT * FROM scheduled_workflows WHERE status = 'scheduled'"
        ).fetchall()
        
        for row in candidates:
            
            try:
                
                scheduled = datetime.fromisoformat(row["run_at"])
                if row["timezone_name"]:
                    scheduled = scheduled.astimezone(ZoneInfo(row["timezone_name"]))
            
            except (ValueError, ZoneInfoNotFoundError):
                
                logger.error("Ignoring scheduled workflow with invalid timestamp id=%s", row["id"])
                
                continue
            
            if scheduled.timestamp() > now.timestamp():
                
                continue
            
            scheduled_text = scheduled.isoformat(timespec = "seconds")
            
            cursor = connection.execute(
                "INSERT OR IGNORE INTO scheduled_workflow_runs(workflow_id, scheduled_for, started_at, status) VALUES (?, ?, ?, 'running')",
                (row["id"],
                 scheduled_text,
                 now_text),
            )
            
            if cursor.rowcount == 0:
                
                continue
            
            if row["recurrence"] == "once":
                
                connection.execute(
                    "UPDATE scheduled_workflows SET status = 'completed', updated_at = ? WHERE id = ? AND status = 'scheduled'",
                    (now_text,
                     row["id"]),
                )
            else:
                
                interval_days = 1 if row["recurrence"] == "daily" else 7
                
                local_now = now.astimezone(scheduled.tzinfo)
                
                elapsed_days = max(0, (local_now.date() - scheduled.date()).days)
                
                intervals = elapsed_days // interval_days + 1
                
                next_run = scheduled + timedelta(days = intervals * interval_days)
                
                connection.execute(
                    "UPDATE scheduled_workflows SET run_at = ?, updated_at = ? WHERE id = ? AND status = 'scheduled'",
                    (next_run.isoformat(timespec = "seconds"),
                     now_text,
                     row["id"]),
                )
            
            claimed.append(
                {
                    "run_id" : cursor.lastrowid,
                    "workflow_id" : row["id"],
                    "workflow" : row["workflow"],
                    "scheduled_for" : scheduled_text
                }
            )
    
    return claimed


def finish_scheduled_workflow_run(
    run_id : int,
    status : str,
    result : str = "",
    error : str = "",
    attempts : int = 1,
) -> None:
    
    if status not in {"succeeded", "failed", "interrupted"}:
        
        raise ValueError("Invalid scheduled workflow run status.")
    
    with _connect() as connection:
        
        _initialize(connection)
        
        connection.execute(
            "UPDATE scheduled_workflow_runs SET finished_at = ?, status = ?, result = ?, error = ?, attempts = ? WHERE id = ? AND status = 'running'",
            (
                datetime.now(timezone.utc).isoformat(timespec = "seconds"),
                status,
                result[:SCHEDULED_WORKFLOW_MAX_RESULT_CHARS],
                error[:SCHEDULED_WORKFLOW_MAX_ERROR_CHARS],
                max(1, attempts),
                run_id
            ),
        )


def recover_interrupted_scheduled_workflow_runs() -> int:
    
    with _connect() as connection:
        
        _initialize(connection)
        
        cursor = connection.execute(
            "UPDATE scheduled_workflow_runs SET finished_at = ?, status = 'interrupted', error = 'Server stopped before the run finished.' WHERE status = 'running'",
            (datetime.now(timezone.utc).isoformat(timespec = "seconds"),
             ),
        )
        
        return cursor.rowcount


def prune_scheduled_workflow_runs(now : datetime | None = None) -> int:
    now = now or datetime.now(timezone.utc)
    cutoff = (now.astimezone(timezone.utc) - timedelta(days = SCHEDULED_WORKFLOW_RUN_RETENTION_DAYS)).isoformat(timespec = "seconds")
    with _connect() as connection:
        _initialize(connection)
        cursor = connection.execute(
            "DELETE FROM scheduled_workflow_runs WHERE status != 'running' AND finished_at IS NOT NULL AND finished_at < ?",
            (cutoff,),
        )
        return cursor.rowcount


def list_scheduled_workflow_runs(workflow_id : int | None = None, limit : int = 20) -> str:
    
    try:
        
        limit = max(1, min(int(limit), SCHEDULED_WORKFLOW_MAX_LIST_LIMIT))
        
        with _connect() as connection:
            
            _initialize(connection)
            
            if workflow_id is None:
                
                rows = connection.execute(
                    "SELECT * FROM scheduled_workflow_runs ORDER BY id DESC LIMIT ?",
                    (limit,
                     )
                ).fetchall()
            else:
                
                rows = connection.execute(
                    "SELECT * FROM scheduled_workflow_runs WHERE workflow_id = ? ORDER BY id DESC LIMIT ?",
                    (workflow_id,
                     limit)
                ).fetchall()
        
        return _json(True, "listed", runs = [dict(row) for row in rows], execution_enabled = True)
    
    except Exception as exception:
        
        logger.exception("Failed to list scheduled workflow runs")
        
        return _json(    
            success = False, 
            status = "storage_error", 
            error = str(exception)
        )
