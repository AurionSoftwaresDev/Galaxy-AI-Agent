from pathlib import Path

from source.config.databasePaths import DATABASES_ROOT_PATH

ACTION_HISTORY_PATH : Path = DATABASES_ROOT_PATH / "tool_action_history.db"
ACTION_HISTORY_BUSY_TIMEOUT_MS : int = 5_000
ACTION_HISTORY_MAX_ARGUMENT_CHARS : int = 4_000
ACTION_HISTORY_MAX_RECORDS : int = 10_000
ACTION_HISTORY_MAX_REVERSIBLE_MOVES : int = 500
ACTION_HISTORY_REVERSIBLE_MOVE_TTL_DAYS : int = 7
ACTION_HISTORY_DEFAULT_LIMIT : int = 20
ACTION_HISTORY_MAX_LIMIT : int = 100
ACTION_HISTORY_SENSITIVE_KEYS : tuple[
    str,
    ...
] = (
    "password",
    "secret",
    "token",
    "api_key",
    "authorization",
    "credential",
    "content",
    "body",
    "workflow",
    "prompt",
    "message",
    "query"
)
