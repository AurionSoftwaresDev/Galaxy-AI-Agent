"""Small process-local read cache, invalidated by SQLite and WAL file changes."""

from copy import deepcopy
from functools import wraps
from pathlib import Path
from threading import RLock

_MEMORY_CACHE : dict[tuple, object] = {}
_CACHE_LOCK = RLock()


def _database_signature(database_path : Path) -> tuple:

    parts = []

    for path in (database_path, Path(f"{database_path}-wal"), Path(f"{database_path}-shm")):

        try:

            stat = path.stat()

            parts.append((stat.st_mtime_ns, stat.st_size))

        except OSError:

            parts.append(None)

    return tuple(parts)


def persistent_cache(database_path : Path, namespace : str):

    """Cache reads only in memory; avoid unsafe pickle files and stale WAL results."""
    def decorator(function):

        @wraps(wrapped = function)
        def wrapper(*args, **kwargs):

            signature = _database_signature(database_path)

            cache_key = (str(database_path), namespace, signature, args, tuple(sorted(kwargs.items())))

            with _CACHE_LOCK:

                if cache_key in _MEMORY_CACHE:

                    return deepcopy(_MEMORY_CACHE[cache_key])

            result = function(*args, **kwargs)

            with _CACHE_LOCK:
                # Drop obsolete entries for this database/namespace on each refresh.
                for old_key in [
                    key for key in _MEMORY_CACHE
                    if key[0] == str(database_path) and key[1] == namespace and key != cache_key
                ]:
                    _MEMORY_CACHE.pop(old_key, None)

                _MEMORY_CACHE[cache_key] = deepcopy(result)

            return result

        return wrapper
        
    return decorator
