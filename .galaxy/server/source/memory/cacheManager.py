
from os import stat_result
import pickle

from copy import deepcopy
from functools import wraps
from pathlib import Path
from threading import RLock


_MEMORY_CACHE = {}
_CACHE_LOCK = RLock()


def persistent_cache(database_path : Path, namespace : str):

    cache_path : Path = database_path.with_suffix(suffix = ".cache")

    def decorator(function):

        @wraps(wrapped = function)
        def wrapper(*args, **kwargs):

            if not database_path.exists():

                return function(*args, **kwargs)

            stat : stat_result = database_path.stat()

            signature = (
                stat.st_mtime_ns,
                stat.st_size
            )

            cacheKey = (
                namespace,
                args,
                tuple(sorted(kwargs.items()))
            )

            memoryKey = (
                str(object = database_path),
                signature,
                cacheKey
            )

            with _CACHE_LOCK:

                if memoryKey in _MEMORY_CACHE:

                    return deepcopy(x = _MEMORY_CACHE[memoryKey])

                cacheData = {}

                if cache_path.exists():

                    try:

                        with cache_path.open(mode = "rb") as file:

                            cacheData = pickle.load(file)

                    except (
                        OSError, 
                        pickle.PickleError, 
                        EOFError, 
                        ValueError
                    ): cacheData = {}

                if (
                    cacheData.get("signature") == signature
                    and cacheKey in cacheData.get("entries", {})
                ):

                    result = cacheData["entries"][cacheKey]

                    _MEMORY_CACHE[memoryKey] = result

                    return deepcopy(x = result)

            result = function(*args, **kwargs)

            with _CACHE_LOCK:

                if cache_path.exists():

                    try:

                        with cache_path.open(mode = "rb") as file:

                            cacheData = pickle.load(file)

                    except (
                        OSError, 
                        pickle.PickleError, 
                        EOFError, 
                        ValueError
                    ): cacheData = {}

                if cacheData.get("signature") != signature:

                    cacheData = {
                        "signature": signature,
                        "entries": {}
                    }

                cacheData.setdefault("entries", {})[cacheKey] = deepcopy(x = result)

                cache_path.parent.mkdir(
                    parents = True,
                    exist_ok = True
                )

                tempPath = cache_path.with_name(
                    name = cache_path.name + ".tmp"
                )

                with tempPath.open(mode = "wb") as file:

                    pickle.dump(
                        obj = cacheData,
                        file = file,
                        protocol = pickle.HIGHEST_PROTOCOL
                    )

                tempPath.replace(target = cache_path)

                _MEMORY_CACHE[memoryKey] = deepcopy(x = result)

            return result

        return wrapper

    return decorator