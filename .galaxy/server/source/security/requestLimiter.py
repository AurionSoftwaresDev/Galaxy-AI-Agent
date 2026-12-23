"""Small in-process sliding-window limits for the local HTTP and WS API."""

from __future__ import annotations

import hashlib
import time
from collections import deque

_requests : dict[
    tuple[
        str,
        str
    ],
    deque[float]
] = {}
_WINDOW_SECONDS = 60.0
_MAX_BUCKETS = 4096


def principal_id(
    authorization : str | None,
    fallback : str,
) -> str:
    
    if authorization and authorization.startswith(
        "Bearer ",
    ):
        
        token = authorization[7:].strip().encode(
            "utf-8",
        )
        
        if token:
            
            return hashlib.sha256(
                token,
            ).hexdigest()
    
    return fallback or "unknown-local-client"


def allow_request(
    principal : str,
    bucket : str,
    limit : int,
    window_seconds : float = _WINDOW_SECONDS,
) -> tuple[
    bool,
    int
]:
    
    now = time.monotonic()
    
    key = (principal, bucket)
    
    timestamps = _requests.setdefault(
        key,
        deque(),
    )
    
    cutoff = now - window_seconds
    
    while timestamps and timestamps[0] <= cutoff:
        
        timestamps.popleft()

    if len(
        timestamps,
    ) >= limit:
        
        retry_after = max(
            1,
            int(
                timestamps[0] + window_seconds - now + 0.999,
            ),
        )
        
        return False, retry_after

    timestamps.append(
        now,
    )
    
    if len(
        _requests,
    ) > _MAX_BUCKETS:
        
        stale_cutoff = now - window_seconds
        
        stale_keys = [
            stored_key for stored_key, stored in _requests.items()
            if not stored or stored[-1] <= stale_cutoff
        ]
        
        for stored_key in stale_keys[:len(
            _requests,
        ) - _MAX_BUCKETS]:
            
            _requests.pop(
                stored_key,
                None,
            )
    
    return True, 0
