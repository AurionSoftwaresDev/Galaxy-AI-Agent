"""Small, bounded process-local cache for SQLite-backed read operations."""

from collections import OrderedDict
from copy import deepcopy
from functools import wraps
from inspect import signature
from pathlib import Path
from threading import RLock

_MAX_CACHE_ENTRIES = 128
_MEMORY_CACHE : OrderedDict[tuple, object] = OrderedDict()
_CACHE_LOCK = RLock()


def _database_key(database_path : Path) -> str:

    return str(database_path.resolve())


def _database_signature(database_path : Path) -> tuple:

    parts = []

    for path in (database_path, Path(f"{database_path}-wal"), Path(f"{database_path}-shm")):

        try:

            stat = path.stat()

            parts.append((stat.st_mtime_ns, stat.st_size))

        except OSError:

            parts.append(None)

    return tuple(parts)


def invalidate_cache(database_path : Path, namespace : str | None = None) -> None:

    """Remove cached reads after a write to the database."""
    database = _database_key(database_path)

    with _CACHE_LOCK:

        for key in tuple(_MEMORY_CACHE):

            if key[0] == database and (namespace is None or key[1] == namespace):

                _MEMORY_CACHE.pop(key, None)


def persistent_cache(database_path : Path, namespace : str):

    """Cache reads in memory, with SQLite file changes as a cross-process fallback."""
    database = _database_key(database_path)

    def decorator(function):

        function_id = (function.__module__, function.__qualname__)
        function_signature = signature(function)

        @wraps(function)
        def wrapper(*args, **kwargs):

            bound_arguments = function_signature.bind(*args, **kwargs)
            bound_arguments.apply_defaults()
            call_key = tuple(bound_arguments.arguments.items())
            signature_on_disk = _database_signature(database_path)
            cache_key = (
                database,
                namespace,
                function_id,
                signature_on_disk,
                call_key,
            )

            with _CACHE_LOCK:

                if cache_key in _MEMORY_CACHE:

                    _MEMORY_CACHE.move_to_end(cache_key)

                    return deepcopy(_MEMORY_CACHE[cache_key])

            result = function(*args, **kwargs)

            with _CACHE_LOCK:

                # Keep only the newest database snapshot for this read operation.
                for old_key in tuple(_MEMORY_CACHE):

                    if (
                        old_key[0] == database
                        and old_key[1] == namespace
                        and old_key[2] == function_id
                        and old_key[3] != signature_on_disk
                    ):

                        _MEMORY_CACHE.pop(old_key, None)

                _MEMORY_CACHE[cache_key] = deepcopy(result)
                _MEMORY_CACHE.move_to_end(cache_key)

                while len(_MEMORY_CACHE) > _MAX_CACHE_ENTRIES:

                    _MEMORY_CACHE.popitem(last = False)

            return result

        return wrapper

    return decorator