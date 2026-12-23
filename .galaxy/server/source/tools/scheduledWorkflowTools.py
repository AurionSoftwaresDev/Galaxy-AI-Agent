"""LangChain tools to manage saved scheduled workflow definitions."""

import json

from langchain_core.tools import StructuredTool

from source.models.toolModels.scheduledWorkflowModels import (
    CreateScheduledWorkflowModel,
    ListScheduledWorkflowRunsModel,
    ListScheduledWorkflowsModel,
    ScheduledWorkflowIdModel,
)
from source.security.permissionManager import PermissionManager
from source.tools.features.scheduledWorkflows import (
    change_scheduled_workflow_status,
    create_scheduled_workflow,
    list_scheduled_workflow_runs,
    list_scheduled_workflows,
)
from source.utils.logger import logger


def create_workflow_with_approval(workflow : str, run_at : str, recurrence : str = "once", timezone_name : str | None = None) -> str:
    
    try:
        
        permission = PermissionManager(
            data = {
                "tool_name" : "create_scheduled_workflow",
                "title" : "Save a scheduled workflow definition",
                "details" : f"Run at {run_at} ({recurrence}, timezone={timezone_name or 'offset from run_at'}); exact plan:\n{workflow}",
            }
        ).askPermission()
        
        if permission is not True:
            
            return '{"success": false, "status": "approval_denied"}'
        
        return create_scheduled_workflow(workflow, run_at, recurrence, timezone_name)
    
    except Exception as exception:
        
        logger.exception("Could not request approval for scheduled workflow")
        
        return json.dumps({"success" : False, "status" : "approval_error", "error" : str(exception)})


def pause_scheduled_workflow(workflow_id : int) -> str:
    
    return change_scheduled_workflow_status(workflow_id, "pause")


def resume_scheduled_workflow(workflow_id : int) -> str:
    
    return change_scheduled_workflow_status(workflow_id, "resume")


def cancel_scheduled_workflow(workflow_id : int) -> str:
    
    return change_scheduled_workflow_status(workflow_id, "cancel")


createScheduledWorkflowTool : StructuredTool = StructuredTool.from_function(
    func = create_workflow_with_approval,
    name = "create_scheduled_workflow",
    description = "Schedule a one-time, daily, or weekly read-only research task. run_at must include an offset; optionally provide an IANA timezone such as Asia/Kolkata to preserve local recurrence across daylight-saving changes. At run time it may use only date/time, news/web research, and system inspection tools; it cannot write, send, delete, or run commands. Creation requires approval. Review runs with list_scheduled_workflow_runs.",
    args_schema = CreateScheduledWorkflowModel,
)
listScheduledWorkflowsTool : StructuredTool = StructuredTool.from_function(
    func = list_scheduled_workflows,
    name = "list_scheduled_workflows",
    description = "List saved scheduled workflow definitions and their scheduled, paused, cancelled, or completed state.",
    args_schema = ListScheduledWorkflowsModel,
)
pauseScheduledWorkflowTool : StructuredTool = StructuredTool.from_function(
    func = pause_scheduled_workflow,
    name = "pause_scheduled_workflow",
    description = "Pause an active scheduled workflow definition by its ID.",
    args_schema = ScheduledWorkflowIdModel,
)
resumeScheduledWorkflowTool : StructuredTool = StructuredTool.from_function(
    func = resume_scheduled_workflow,
    name = "resume_scheduled_workflow",
    description = "Resume a paused scheduled workflow definition by its ID.",
    args_schema = ScheduledWorkflowIdModel,
)
cancelScheduledWorkflowTool : StructuredTool = StructuredTool.from_function(
    func = cancel_scheduled_workflow,
    name = "cancel_scheduled_workflow",
    description = "Cancel a saved scheduled workflow definition by its ID.",
    args_schema = ScheduledWorkflowIdModel,
)
listScheduledWorkflowRunsTool : StructuredTool = StructuredTool.from_function(
    func = list_scheduled_workflow_runs,
    name = "list_scheduled_workflow_runs",
    description = "Review recent run outcomes and results from scheduled read-only research workflows.",
    args_schema = ListScheduledWorkflowRunsModel,
)
