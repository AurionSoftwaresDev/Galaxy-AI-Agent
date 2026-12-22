"""Approval-gated tools for the local personal task list."""

import json

from langchain_core.tools import StructuredTool

from source.models.toolModels.personalTaskModels import (
    CreatePersonalTaskModel,
    DeletePersonalTaskModel,
    ListPersonalTasksModel,
    SetPersonalTaskStatusModel,
    UpdatePersonalTaskModel,
)
from source.security.permissionManager import PermissionManager
from source.tools.features.personalTasks import (
    create_personal_task,
    delete_personal_task,
    get_personal_task,
    list_personal_tasks,
    set_personal_task_status,
    update_personal_task,
)
from source.utils.logger import logger


def _denied() -> str:
    
    return json.dumps(
        {
            "success" : False,
            "status" : "approval_denied",
        },
    )


def _approved(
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
            "Could not request personal-task approval",
        )
        
        return False


def _read_task(
    task_id : int,
) -> tuple[
    dict | None,
    str | None
]:
    
    try:
        
        return get_personal_task(
            task_id,
        ), None
    
    except Exception as error:
        
        logger.exception(
            "Could not read personal task",
        )
        
        return None, str(
            error,
        )


def create_task_with_approval(
    title : str,
    notes : str = "",
    due_date : str = "",
    priority : str = "normal",
) -> str:
    
    if not _approved(
        "create_personal_task",
        "Add a task to the personal list",
        f"Task: {title}\nDue: {due_date or 'not set'}\nPriority: {priority}",
    ):
        
        return _denied()
    
    return create_personal_task(
        title,
        notes,
        due_date,
        priority,
    )


def update_task_with_approval(
    task_id : int,
    title : str | None = None,
    notes : str | None = None,
    due_date : str | None = None,
    priority : str | None = None,
) -> str:
    
    current, error = _read_task(
        task_id,
    )
    
    if error is not None:
        
        return json.dumps(
            {
                "success" : False,
                "status" : "read_failed",
                "error" : error,
            },
        )
    
    if current is None:
        
        return json.dumps(
            {
                "success" : False,
                "status" : "not_found",
                "task_id" : task_id,
            },
        )
    
    changes = {
        key: value
        for key, value in {
        "title" : title,
        "notes" : notes,
        "due_date" : due_date,
        "priority" : priority,
    }.items() if value is not None
    }
    
    if not changes:
        
        return json.dumps(
            {
                "success" : False,
                "status" : "no_changes",
            },
        )
    
    if not _approved(
        "update_personal_task",
        "Update a personal task",
        f"Task ID: {task_id}\nCurrent title: {current['title']}\nChanges: {json.dumps(changes, ensure_ascii = False)}",
    ):
        
        return _denied()
    
    return update_personal_task(
        task_id,
        title,
        notes,
        due_date,
        priority,
    )


def set_task_status_with_approval(
    task_id : int,
    completed : bool = True,
) -> str:
    
    current, error = _read_task(
        task_id,
    )
    
    if error is not None:
        
        return json.dumps(
            {
                "success" : False,
                "status" : "read_failed",
                "error" : error,
            },
        )
    
    if current is None:
        
        return json.dumps(
            {
                "success" : False,
                "status" : "not_found",
                "task_id" : task_id,
            },
        )
    
    action = "Complete" if completed else "Reopen"
    
    if not _approved(
        "set_personal_task_status",
        f"{action} a personal task",
        f"Task ID: {task_id}\nTask: {current['title']}",
    ):
        
        return _denied()
    
    return set_personal_task_status(
        task_id,
        completed,
    )


def delete_task_with_approval(
    task_id : int,
) -> str:
    
    current, error = _read_task(
        task_id,
    )
    
    if error is not None:
        
        return json.dumps(
            {
                "success" : False,
                "status" : "read_failed",
                "error" : error,
            },
        )
    
    if current is None:
        
        return json.dumps(
            {
                "success" : False,
                "status" : "not_found",
                "task_id" : task_id,
            },
        )
    
    if not _approved(
        "delete_personal_task",
        "Delete a personal task",
        f"Permanently remove task ID {task_id}: {current['title']}",
    ):
        
        return _denied()
    
    return delete_personal_task(
        task_id,
    )


createPersonalTaskTool : StructuredTool = StructuredTool.from_function(
    func = create_task_with_approval,
    name = "create_personal_task",
    description = "Add a task to the user's local personal task list. Use only when asked to save a to-do; mutations require approval. Due dates must be ISO dates or date-times and should be omitted when unclear.",
    args_schema = CreatePersonalTaskModel,
)
listPersonalTasksTool : StructuredTool = StructuredTool.from_function(
    func = list_personal_tasks,
    name = "list_personal_tasks",
    description = "List and optionally search local personal tasks. Use status open, completed, or all; open tasks are ordered by due date and priority. This is separate from unattended scheduled workflows.",
    args_schema = ListPersonalTasksModel,
)
updatePersonalTaskTool : StructuredTool = StructuredTool.from_function(
    func = update_task_with_approval,
    name = "update_personal_task",
    description = "Change the title, notes, ISO due date, or priority of one local personal task by ID. Mutations require approval; use an empty due_date to clear it.",
    args_schema = UpdatePersonalTaskModel,
)
setPersonalTaskStatusTool : StructuredTool = StructuredTool.from_function(
    func = set_task_status_with_approval,
    name = "set_personal_task_status",
    description = "Mark one local personal task complete or reopen it by ID. Mutations require approval.",
    args_schema = SetPersonalTaskStatusModel,
)
deletePersonalTaskTool : StructuredTool = StructuredTool.from_function(
    func = delete_task_with_approval,
    name = "delete_personal_task",
    description = "Permanently delete one local personal task by ID after user approval.",
    args_schema = DeletePersonalTaskModel,
)
