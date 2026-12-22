"""Approval-gated LangChain tools for Google Tasks."""

import json

from langchain_core.tools import StructuredTool

from source.models.toolModels.googleTasksModels import (
    CreateGoogleTaskModel,
    DeleteGoogleTaskModel,
    ListGoogleTaskListsModel,
    ListGoogleTasksModel,
    SetGoogleTaskStatusModel,
    UpdateGoogleTaskModel,
)
from source.security.permissionManager import PermissionManager
from source.services.googleTasks import (
    create_google_task,
    delete_google_task,
    list_google_task_lists,
    list_google_tasks,
    set_google_task_status,
    update_google_task,
)
from source.utils.logger import logger


def _permission(
    tool_name : str,
    title : str,
    details : str,
) -> bool:
    
    try:
        
        return PermissionManager(
            data = {
                "tool_name" : tool_name,
                "title" : title,
                "details" : details,
            },
        ).askPermission() is True
    
    except Exception:
        
        logger.exception(
            "Could not request Google Tasks approval",
        )
        
        return False


def _denied() -> str:
    
    return json.dumps(
        {
            "success" : False,
            "status" : "approval_denied",
        },
    )


def list_task_lists_with_approval(
    limit : int = 20,
) -> str:
    
    if not _permission(
        "list_google_task_lists",
        "Read Google Tasks list names",
        f"Read up to {limit} task-list names from the connected Google account.",
    ):
        
        return _denied()
    
    return list_google_task_lists(
        limit,
    )


def list_tasks_with_approval(
    task_list_id : str = "@default",
    include_completed : bool = False,
    limit : int = 25,
) -> str:
    
    if not _permission(
        "list_google_tasks",
        "Read Google Tasks items",
        f"Task list ID: {task_list_id}; include completed: {include_completed}; maximum results: {limit}.",
    ):
        
        return _denied()
    
    return list_google_tasks(
        task_list_id,
        include_completed,
        limit,
    )


def create_task_with_approval(
    title : str,
    notes : str = "",
    due_date : str = "",
    task_list_id : str = "@default",
) -> str:
    
    if not _permission(
        "create_google_task",
        "Create a Google Task",
        f"List: {task_list_id}; title: {title}; due date: {due_date or 'not set'}.",
    ):
        
        return _denied()
    
    return create_google_task(
        title,
        notes,
        due_date,
        task_list_id,
    )


def update_task_with_approval(
    task_id : str,
    task_list_id : str = "@default",
    title : str | None = None,
    notes : str | None = None,
    due_date : str | None = None,
) -> str:
    
    changes = {
        key: value
        for key, value in {
        "title" : title,
        "notes" : notes,
        "due_date" : due_date,
    }.items() if value is not None
    }
    
    if not changes:
        
        return json.dumps(
            {
                "success" : False,
                "status" : "no_changes",
            },
        )
    
    if not _permission(
        "update_google_task",
        "Update a Google Task",
        f"List: {task_list_id}; task ID: {task_id}; changes: {json.dumps(changes, ensure_ascii = False)}.",
    ):
        
        return _denied()
    
    return update_google_task(
        task_id,
        task_list_id,
        title,
        notes,
        due_date,
    )


def set_task_status_with_approval(
    task_id : str,
    task_list_id : str = "@default",
    completed : bool = True,
) -> str:
    
    action = "Complete" if completed else "Reopen"
    
    if not _permission(
        "set_google_task_status",
        f"{action} a Google Task",
        f"List: {task_list_id}; task ID: {task_id}.",
    ):
        
        return _denied()
    
    return set_google_task_status(
        task_id,
        task_list_id,
        completed,
    )


def delete_task_with_approval(
    task_id : str,
    task_list_id : str = "@default",
) -> str:
    
    if not _permission(
        "delete_google_task",
        "Delete a Google Task",
        f"Permanently delete task ID {task_id} from list {task_list_id}.",
    ):
        
        return _denied()
    
    return delete_google_task(
        task_id,
        task_list_id,
    )


listGoogleTaskListsTool : StructuredTool = StructuredTool.from_function(
    func = list_task_lists_with_approval,
    name = "list_google_task_lists",
    description = "List task-list IDs and titles in the connected Google account. Requires explicit approval because it reads personal account data.",
    args_schema = ListGoogleTaskListsModel,
)
listGoogleTasksTool : StructuredTool = StructuredTool.from_function(
    func = list_tasks_with_approval,
    name = "list_google_tasks",
    description = "List tasks in a Google task list (default list ID is @default). Can include completed/hidden tasks. Requires explicit approval because it reads personal account data.",
    args_schema = ListGoogleTasksModel,
)
createGoogleTaskTool : StructuredTool = StructuredTool.from_function(
    func = create_task_with_approval,
    name = "create_google_task",
    description = "Create a Google Task in the selected task list. Requires explicit approval. Google Tasks stores due dates by day; any time component is discarded.",
    args_schema = CreateGoogleTaskModel,
)
updateGoogleTaskTool : StructuredTool = StructuredTool.from_function(
    func = update_task_with_approval,
    name = "update_google_task",
    description = "Update a Google Task title, notes, or due date by task ID. Pass an empty due_date to clear it. Requires explicit approval.",
    args_schema = UpdateGoogleTaskModel,
)
setGoogleTaskStatusTool : StructuredTool = StructuredTool.from_function(
    func = set_task_status_with_approval,
    name = "set_google_task_status",
    description = "Mark a Google Task complete or reopen it by task ID. Requires explicit approval.",
    args_schema = SetGoogleTaskStatusModel,
)
deleteGoogleTaskTool : StructuredTool = StructuredTool.from_function(
    func = delete_task_with_approval,
    name = "delete_google_task",
    description = "Permanently delete a Google Task by task ID. Requires explicit approval.",
    args_schema = DeleteGoogleTaskModel,
)
