"""Bridge synchronous agent tools to a UI permission decision over WebSocket."""

from __future__ import annotations

import asyncio
import threading
import uuid
from concurrent.futures import TimeoutError as FutureTimeoutError
from typing import Any

from fastapi import WebSocket

from source.utils.logger import logger


class WebSocketPermissionBroker:
    def __init__(self, websocket: WebSocket, timeout_seconds: float = 120.0) -> None:
        self.websocket = websocket
        self.loop = asyncio.get_running_loop()
        self.timeout_seconds = timeout_seconds
        self._send_lock = asyncio.Lock()
        self._pending: dict[str, asyncio.Future[bool]] = {}
        self._closed = False

    async def send_json(self, payload: dict[str, Any]) -> None:
        async with self._send_lock:
            if not self._closed:
                await self.websocket.send_json(payload)

    async def _request(self, data: dict[str, Any]) -> bool:
        request_id = uuid.uuid4().hex
        decision: asyncio.Future[bool] = self.loop.create_future()
        self._pending[request_id] = decision
        try:
            await self.send_json({
                "type": "permission_request",
                "payload": {
                    "request_id": request_id,
                    "tool_name": data.get("tool_name", "protected tool"),
                    "title": data.get("title", "Approval required"),
                    "details": str(data.get("details", "")),
                },
            })
            return await asyncio.wait_for(decision, timeout=self.timeout_seconds)
        except (TimeoutError, RuntimeError, OSError):
            logger.warning("Permission request timed out or the UI disconnected; denying it.")
            return False
        finally:
            self._pending.pop(request_id, None)

    def request(self, data: dict[str, Any]) -> bool:
        if self._closed:
            return False
        future = asyncio.run_coroutine_threadsafe(self._request(data), self.loop)
        try:
            return bool(future.result(timeout=self.timeout_seconds + 5))
        except FutureTimeoutError:
            future.cancel()
            logger.warning("Permission decision did not arrive in time; denying the operation.")
            return False

    def resolve(self, payload: dict[str, Any]) -> None:
        request_id = payload.get("request_id")
        decision = self._pending.get(request_id) if isinstance(request_id, str) else None
        if decision is not None and not decision.done():
            decision.set_result(payload.get("approved") is True)

    def close(self) -> None:
        self._closed = True
        for decision in self._pending.values():
            if not decision.done():
                decision.set_result(False)


_active_broker: WebSocketPermissionBroker | None = None
_broker_lock = threading.RLock()


def set_active_permission_broker(broker: WebSocketPermissionBroker | None) -> None:
    global _active_broker
    with _broker_lock:
        _active_broker = broker


def request_ui_permission(data: dict[str, Any]) -> bool | None:
    with _broker_lock:
        broker = _active_broker
    return broker.request(data) if broker is not None else None
