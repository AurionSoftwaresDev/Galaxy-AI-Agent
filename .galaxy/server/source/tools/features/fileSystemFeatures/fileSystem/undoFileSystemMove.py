"""Approval-gated, single-use undo for a recorded filesystem move."""

import json
import re
import shutil
from pathlib import Path

from source.memory.toolActionHistory import (
    claim_reversible_file_move,
    finish_reversible_file_move,
    get_reversible_file_move,
)
from source.security.permissionManager import PermissionManager
from source.terminal.ui.context import terminalUI
from source.tools.filesystemSafety import ensure_allowed_path
from source.utils.logger import logger

_TOKEN_PATTERN = re.compile(r"^[0-9a-f]{32}$")


def _result(success : bool, status : str, **details : object) -> str:
    
    return json.dumps(
        obj = {
            "success" : success,
            "status" : status,
            **details
        },
        ensure_ascii = False,
        indent = 2
    )


def undo_file_system_move(undo_token : str, dry_run : bool = False) -> str:

    if not _TOKEN_PATTERN.fullmatch(string = undo_token):
        
        return _result(
            success = False,
            status = "invalid_undo_token",
            error = "Use the undo token returned by a successful move."
        )

    record = get_reversible_file_move(token = undo_token)
    
    if record is None:
        
        return _result(
            success = False,
            status = "undo_unavailable",
            error = "This move token is unknown, expired, already used, or being undone."
        )

    try:
        
        original = ensure_allowed_path(path = Path(record["original_path"]))
        
        moved = ensure_allowed_path(path = Path(record["moved_path"]))
        
        if not moved.exists():
            
            return _result(
                success = False,
                status = "moved_item_not_found", 
                moved_path = str(moved)
            )
        
        if original.exists():
            
            return _result(
                success = False, 
                status = "restore_destination_exists", 
                original_path = str(object = original)
            )
        
        if not original.parent.is_dir():
            
            return _result(
                success = False,
                status = "original_folder_unavailable",
                original_parent = str(object= original.parent)
            )

        if dry_run:
            
            return _result(
                success = True,
                status = "preview",
                current_path = str(object = moved),
                restore_path = str(object = original),
                item_type = record["item_type"],
                action_performed = False,
            )

        permission = PermissionManager(
            data = {
                "tool_name" : "undo_file_system_move",
                "title" : "Restore a previously moved file or folder",
                "details" : f"{moved} → {original}",
            },
            beforePrompt = terminalUI.pause,
            afterPrompt = terminalUI.resume,
        ).askPermission()
        
        approved = permission is True or (
            isinstance(permission,
                       dict) and permission.get("Success") is True
        )
        
        if not approved:
            
            return _result(success = False, status = "approval_denied")

        claimed = claim_reversible_file_move(token = undo_token)
        
        if claimed is None:
            
            return _result(
                success = False,
                status = "undo_unavailable",
                error = "This move token is no longer available."
            )

        try:
            
            original = ensure_allowed_path(path = Path(claimed["original_path"]))
            
            moved = ensure_allowed_path(path = Path(claimed["moved_path"]))
            
            if not moved.exists() or original.exists() or not original.parent.is_dir():
                
                finish_reversible_file_move(token = undo_token, undone = False)
                
                return _result(
                    success = False,
                    status = "filesystem_state_changed",
                    current_path = str( object = moved),
                    restore_path = str( object = original)
                )

            shutil.move(src = str(object = moved), dst = str(object = original))
            
            restored = original.exists() and not moved.exists()
            
            finish_reversible_file_move(token = undo_token, undone = restored)
            
            if not restored:
                
                return _result(
                    success = False,
                    status = "verification_failed",
                    current_path = str(moved),
                    restore_path = str(original)
                )

            logger.info("Restored filesystem move to %s", original)
            
            return _result(
                success = True,
                status = "move_undone",
                restored_path = str(object = original),
                item_type = claimed["item_type"],
                verified = True,
            )
        except Exception:
            
            finish_reversible_file_move(token = undo_token, undone = False)
            
            raise

    except PermissionError as exception:
        
        return _result(
            success = False, 
            status = "permission_denied", 
            error = str(object = exception)
        )

    except OSError as exception:
        
        logger.exception("Could not undo filesystem move")
        
        return _result(
            success = False, 
            status = "filesystem_error", 
            error = str(exception)
        )

    except Exception as exception:
        
        logger.exception("Unexpected filesystem move undo error")
        
        return _result(
            success = False, 
            status = "unexpected_error", 
            error = type(exception).__name__)
