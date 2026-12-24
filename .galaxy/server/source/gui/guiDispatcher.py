"""Run Qt desktop work on the process main thread without blocking agent tools."""

from __future__ import annotations

import os
import queue
import threading
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any


@dataclass
class _GuiCall:
    
    callback : Callable[
        [],
        Any
    ]
    
    done : threading.Event = field(
        default_factory = threading.Event,
    )
    
    result : Any = None
    
    error : BaseException | None = None
    
    cancelled : bool = False


_owner_thread = threading.get_ident()
_pending : queue.Queue[_GuiCall] = queue.Queue()
_ready = False


def bootstrap_gui() -> bool:
    
    """Create the shared QApplication on the server/CLI main thread."""
    
    global _ready
    
    if os.name != "nt" and not (
        os.environ.get(
            "DISPLAY",
        ) or
        os.environ.get(
            "WAYLAND_DISPLAY",
        )
    ):
        
        return False
    
    # Qt WebEngine requires its widget module before the first QApplication.
    # Maps can be opened later by an agent worker after bootstrap has run.
    from PyQt6.QtWebEngineWidgets import QWebEngineView  # noqa: F401

    from source.applicationInstance import application_main_instance

    application_main_instance.setQuitOnLastWindowClosed(
        False,
    )
    
    _ready = True
    
    return True


def call_on_gui(
    callback : Callable[
        [],
        Any
    ],
    timeout : float = 15,
) -> Any:
    
    if not _ready:
        
        if threading.get_ident() == _owner_thread:
            
            if not bootstrap_gui():
                
                raise RuntimeError(
                    "A graphical desktop session is not available.",
                )
        
        else:
            
            raise RuntimeError(
                "A graphical desktop session is not available.",
            )
    
    if threading.get_ident() == _owner_thread:
        
        return callback()
    
    call = _GuiCall(
        callback,
    )
    
    _pending.put(
        call,
    )
    
    if not call.done.wait(
        timeout,
    ):
        
        call.cancelled = True
        
        raise TimeoutError(
            "The desktop GUI did not respond in time.",
        )
    
    if call.error is not None:
        
        raise RuntimeError(
            "The desktop GUI operation failed.",
        ) from call.error
    
    return call.result


def pump_gui_events() -> None:
    
    if threading.get_ident() != _owner_thread or not _ready:
        
        return
    
    from source.applicationInstance import application_main_instance

    application_main_instance.processEvents()
    
    while True:
        
        try:
            
            call = _pending.get_nowait()
        
        except queue.Empty:
            
            break
        
        if call.cancelled:
            
            call.done.set()
            
            continue
        
        try:
            
            call.result = call.callback()
        
        except BaseException as error:
            
            call.error = error
        
        finally:
            
            call.done.set()
    
    application_main_instance.processEvents()
