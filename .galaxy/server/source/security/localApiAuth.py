"""Shared per-user authentication token for the loopback desktop API."""

from __future__ import annotations

import os
import secrets
import stat
import time
from pathlib import Path

LOCAL_API_TOKEN_PATH = Path.home() / ".galaxy" / "local-api-token"


def get_local_api_token() -> str:
    
    LOCAL_API_TOKEN_PATH.parent.mkdir(
        mode = 0o700,
        parents = True,
        exist_ok = True,
    )
    
    if os.name != "nt":
        
        os.chmod(
            LOCAL_API_TOKEN_PATH.parent,
            0o700,
        )
    
    try:
        
        descriptor = os.open(
            LOCAL_API_TOKEN_PATH,
            os.O_WRONLY | os.O_CREAT | os.O_EXCL,
            0o600,
        )
    
    except FileExistsError:
        
        descriptor = None

    if descriptor is not None:
        
        token = secrets.token_urlsafe(
            48,
        )
        
        try:
            
            with os.fdopen(
                descriptor,
                "w",
                encoding = "ascii",
            ) as token_file:
                
                token_file.write(
                    token,
                )
        
        except Exception:
            
            LOCAL_API_TOKEN_PATH.unlink(
                missing_ok = True,
            )
            
            raise
        
        return token

    file_stat = LOCAL_API_TOKEN_PATH.lstat()
    
    if not stat.S_ISREG(
        file_stat.st_mode,
    ):
        
        raise RuntimeError(
            "Galaxy local API token path must be a regular file.",
        )
    
    token = ""
    
    for _ in range(
        40,
    ):
        
        token = LOCAL_API_TOKEN_PATH.read_text(
            encoding = "ascii",
        ).strip()
        
        if len(
            token,
        ) >= 40:
            
            break
        
        time.sleep(
            0.025,
        )
    
    if len(
        token,
    ) < 40:
        
        raise RuntimeError(
            "Galaxy local API token file is missing or invalid.",
        )
    
    if os.name != "nt":
        
        os.chmod(
            LOCAL_API_TOKEN_PATH,
            0o600,
        )
    
    return token


def has_valid_local_api_token(
    authorization : str | None,
) -> bool:
    
    import hmac

    if not authorization or not authorization.startswith(
        "Bearer ",
    ):
        
        return False
    
    supplied = authorization[7:].strip()
    
    if not supplied:
        
        return False
    
    return hmac.compare_digest(
        supplied,
        get_local_api_token(),
    )


def local_api_headers() -> dict[
    str,
    str
]:
    
    return {
        "Authorization" : f"Bearer {get_local_api_token()}",
    }
