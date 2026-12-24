"""Authenticated encryption and persistence for local integration credentials."""

from __future__ import annotations

import base64
import ctypes
import hashlib
import json
import os
import secrets
import sqlite3
import stat
import time
from contextlib import contextmanager
from pathlib import Path

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from fastapi import HTTPException

from source.config.databasePaths import DATABASES_ROOT_PATH
from source.security.localApiAuth import get_local_api_token

_STORE_PATH = DATABASES_ROOT_PATH / "credentials.db"
_KEY_PATH = Path.home() / ".galaxy" / "credential-store.key"
_STORE_AAD = b"galaxy-credential-store-v1"
_TRANSPORT_AAD = b"galaxy-local-credential-transport-v1"


def _key(
    purpose : bytes,
) -> bytes:

    if purpose == b"storage":
        return _storage_key()

    token = get_local_api_token().encode(
        "ascii",
    )

    return hashlib.sha256(
        b"galaxy-credential-transport-v1\0" + token,
    ).digest()


def _dpapi_protect(data: bytes, protect: bool) -> bytes:
    class DataBlob(ctypes.Structure):
        _fields_ = [("cbData", ctypes.c_uint32), ("pbData", ctypes.POINTER(ctypes.c_ubyte))]

    source_buffer = (ctypes.c_ubyte * len(data)).from_buffer_copy(data)
    source = DataBlob(len(data), source_buffer)
    result = DataBlob()
    crypt = ctypes.windll.crypt32
    crypt.CryptProtectData.argtypes = [ctypes.POINTER(DataBlob), ctypes.c_wchar_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint32, ctypes.POINTER(DataBlob)]
    crypt.CryptUnprotectData.argtypes = [ctypes.POINTER(DataBlob), ctypes.POINTER(ctypes.c_wchar_p), ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint32, ctypes.POINTER(DataBlob)]
    crypt.CryptProtectData.restype = ctypes.c_int
    crypt.CryptUnprotectData.restype = ctypes.c_int
    if protect:
        ok = crypt.CryptProtectData(ctypes.byref(source), "Galaxy credential database", None, None, None, 1, ctypes.byref(result))
    else:
        ok = crypt.CryptUnprotectData(ctypes.byref(source), None, None, None, None, 1, ctypes.byref(result))
    if not ok:
        raise OSError("Windows could not protect the Galaxy credential key.")
    try:
        return ctypes.string_at(result.pbData, result.cbData)
    finally:
        local_free = ctypes.windll.kernel32.LocalFree
        local_free.argtypes = [ctypes.c_void_p]
        local_free.restype = ctypes.c_void_p
        local_free(result.pbData)


def _storage_key() -> bytes:
    _KEY_PATH.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    if os.name != "nt":
        os.chmod(_KEY_PATH.parent, 0o700)
    try:
        encoded = _KEY_PATH.read_bytes()
    except FileNotFoundError:
        raw = secrets.token_bytes(32)
        encoded = _dpapi_protect(raw, True) if os.name == "nt" else raw
        try:
            descriptor = os.open(_KEY_PATH, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        except FileExistsError:
            for _ in range(40):
                try:
                    encoded = _KEY_PATH.read_bytes()
                    if encoded:
                        break
                except FileNotFoundError:
                    pass
                time.sleep(0.025)
            else:
                raise RuntimeError("Galaxy credential key could not be initialized.")
            raw = _dpapi_protect(encoded, False) if os.name == "nt" else encoded
            if len(raw) != 32:
                raise RuntimeError("Galaxy credential key has an invalid size.")
            return raw
        with os.fdopen(descriptor, "wb") as key_file:
            key_file.write(encoded)
            key_file.flush()
            os.fsync(key_file.fileno())
        return raw
    if not stat.S_ISREG(_KEY_PATH.lstat().st_mode):
        raise PermissionError("Galaxy credential key must be a regular file.")
    raw = _dpapi_protect(encoded, False) if os.name == "nt" else encoded
    if os.name != "nt" and os.stat(_KEY_PATH, follow_symlinks=False).st_mode & (stat.S_IRWXG | stat.S_IRWXO):
        raise PermissionError("Galaxy credential key permissions are too broad.")
    if len(raw) != 32:
        raise RuntimeError("Galaxy credential key has an invalid size.")
    return raw


def encrypt_transport(
    value : dict,
    direction : str,
) -> dict[
    str,
    str
]:

    nonce = os.urandom(
        12,
    )

    aad = _TRANSPORT_AAD + b":" + direction.encode(
        "ascii",
    )

    encrypted = AESGCM(
        _key(
            b"transport",
        ),
    ).encrypt(
        nonce,
        json.dumps(
            value,
            separators = (
                ",",
                ":"
            ),
        ).encode(
            "utf-8",
        ),
        aad,
    )

    return {
        "nonce" : base64.b64encode(
            nonce,
        ).decode(
            "ascii",
        ),
        "ciphertext" : base64.b64encode(
            encrypted,
        ).decode(
            "ascii",
        ),
    }


def decrypt_transport(
    payload : dict[
        str,
        str
    ],
    direction : str,
) -> dict:

    try:

        nonce = base64.b64decode(
            payload["nonce"],
            validate = True,
        )

        encrypted = base64.b64decode(
            payload["ciphertext"],
            validate = True,
        )

        if len(
            nonce,
        ) != 12 or len(
            encrypted,
        ) > 16_384:

            raise ValueError(
                "Invalid encrypted payload size.",
            )

        aad = _TRANSPORT_AAD + b":" + direction.encode(
            "ascii",
        )

        value = json.loads(
            AESGCM(
                _key(
                    b"transport",
                ),
            ).decrypt(
                nonce,
                encrypted,
                aad,
            ),
        )

        if not isinstance(
            value,
            dict,
        ):

            raise ValueError(
                "Invalid encrypted payload.",
            )

        return value

    except (KeyError, ValueError, TypeError, json.JSONDecodeError) as error:

        raise HTTPException(
            status_code = 400,
            detail = "Credential payload could not be authenticated.",
        ) from error

    except Exception as error:

        # InvalidTag is deliberately converted to a generic response.
        raise HTTPException(
            status_code = 400,
            detail = "Credential payload could not be authenticated.",
        ) from error


def _connect() -> sqlite3.Connection:

    DATABASES_ROOT_PATH.mkdir(
        parents = True,
        exist_ok = True,
        mode = 0o700,
    )

    if os.name != "nt":

        os.chmod(
            DATABASES_ROOT_PATH,
            0o700,
        )

    if _STORE_PATH.exists() and not stat.S_ISREG(_STORE_PATH.lstat().st_mode):
        raise PermissionError("Galaxy credential database must be a regular file.")

    connection = sqlite3.connect(
        _STORE_PATH,
        timeout = 5,
    )

    try:

        if os.name != "nt":

            os.chmod(
                _STORE_PATH,
                0o600,
            )

        connection.execute(
            "PRAGMA journal_mode=DELETE",
        )

        connection.execute(
            "CREATE TABLE IF NOT EXISTS credentials (name TEXT PRIMARY KEY, nonce BLOB NOT NULL, ciphertext BLOB NOT NULL)",
        )

        connection.commit()

        return connection

    except Exception:

        connection.close()

        raise


@contextmanager
def _connection():
    connection = _connect()
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def get_credential(
    name : str,
) -> str | None:

    with _connection() as connection:

        row = connection.execute(
            "SELECT nonce, ciphertext FROM credentials WHERE name = ?",
            (name, ),
        ).fetchone()

    if row is None:

        return None

    try:

        return AESGCM(
            _key(
                b"storage",
            ),
        ).decrypt(
            row[0],
            row[1],
            _STORE_AAD + b":" +
                                                name.encode(
                "ascii",
            ),
        ).decode(
            "utf-8",
        )

    except Exception as error:

        raise RuntimeError(
            f"Encrypted credential {name} failed authentication; refusing to use it.",
        ) from error


def get_all_credentials() -> dict[
    str,
    str
]:

    with _connection() as connection:

        rows = connection.execute(
            "SELECT name, nonce, ciphertext FROM credentials",
        ).fetchall()

    result = {}

    for name, nonce, ciphertext in rows:

        try:

            result[name] = AESGCM(
                _key(
                    b"storage",
                ),
            ).decrypt(
                nonce,
                ciphertext,
                _STORE_AAD + b":" + name.encode(
                    "ascii",
                ),
            ).decode(
                "utf-8",
            )

        except Exception as error:

            raise RuntimeError(
                f"Encrypted credential {name} failed authentication; refusing to use it.",
            ) from error

    return result


def set_credential(
    name : str,
    value : str,
) -> None:

    nonce = os.urandom(
        12,
    )

    ciphertext = AESGCM(
        _key(
            b"storage",
        ),
    ).encrypt(
        nonce,
        value.encode(
            "utf-8",
        ),
        _STORE_AAD + b":" + name.encode(
            "ascii",
        ),
    )

    with _connection() as connection:

        connection.execute(
            "INSERT INTO credentials(name, nonce, ciphertext) VALUES(?, ?, ?) ON CONFLICT(name) DO UPDATE SET nonce=excluded.nonce, ciphertext=excluded.ciphertext",
            (name, nonce, ciphertext),
        )

        connection.commit()


def remove_credential(
    name : str,
) -> None:

    with _connection() as connection:

        connection.execute(
            "DELETE FROM credentials WHERE name = ?",
            (name, ),
        )

        connection.commit()


def encrypted_names() -> set[str]:

    with _connect() as connection:

        return {row[0] for row in connection.execute(
            "SELECT name FROM credentials",
        )}


def legacy_env_values(
    path : Path,
    allowed : set[str],
) -> dict[
    str,
    str
]:

    from dotenv import dotenv_values

    return {
        name: str(
        value,
    )
        for name, value in dotenv_values(
        path,
    ).items()
        if name in allowed and value is not None and str(
        value,
    ).strip()
    }


def load_credential_environment() -> None:

    for name, value in get_all_credentials().items():

        os.environ[name] = value
