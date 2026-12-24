"""Local productivity tools adapted from the internal JARVIS tool groups."""

import json
import sqlite3
import webbrowser
from datetime import date, datetime, timezone

from langchain_core.tools import StructuredTool
from pydantic import BaseModel, Field

from source.config.databasePaths import DATABASES_ROOT_PATH
from source.memory.toolActionHistory import list_tool_actions

_WORKFLOWS_PATH = DATABASES_ROOT_PATH / "tool_workflows.json"
_HEALTH_PATH = DATABASES_ROOT_PATH / "health_log.db"
_RUNBOOK_PATH = DATABASES_ROOT_PATH / "runbooks.json"


class WorkflowNameModel(BaseModel):
    
    name : str = Field(
        min_length = 1,
        max_length = 80,
    )


class WorkflowStepModel(WorkflowNameModel):
    
    tool_name : str = Field(
        min_length = 1,
        max_length = 100,
    )
    
    arguments_json : str = Field(
        default = "{}",
        max_length = 4000,
    )
    
    description : str = Field(
        default = "",
        max_length = 200,
    )


def _read_workflows() -> dict:
    
    try:
        
        return json.loads(
            _WORKFLOWS_PATH.read_text(
                "utf-8",
            ),
        )
    
    except FileNotFoundError:
        
        return {}


def start_workflow_recording(
    name : str,
) -> str:
    
    data = _read_workflows()
    
    data["__recording__"] = {
        "name" : name,
        "steps" : [],
    }
    
    _WORKFLOWS_PATH.parent.mkdir(
        parents = True,
        exist_ok = True,
    )
    
    _WORKFLOWS_PATH.write_text(
        json.dumps(
            data,
            ensure_ascii = False,
            indent = 2,
        ),
        "utf-8",
    )
    
    return json.dumps(
        {
            "success" : True,
            "recording" : name,
        },
    )


def add_workflow_step(
    name : str,
    tool_name : str,
    arguments_json : str = "{}",
    description : str = "",
) -> str:
    
    data = _read_workflows()
    
    recording = data.get(
        "__recording__",
    )
    
    if not recording:
        
        return json.dumps(
            {
                "success" : False,
                "error" : "No workflow recording is active.",
            },
        )
    
    if recording.get(
        "name",
    ) != name:
        
        return json.dumps(
            {
                "success" : False,
                "error" : "Workflow name does not match the active recording.",
            },
        )
    
    try:
        
        arguments = json.loads(
            arguments_json,
        )
    
    except json.JSONDecodeError:
        
        return json.dumps(
            {
                "success" : False,
                "error" : "arguments_json must be valid JSON.",
            },
        )
    
    recording["steps"].append(
        {
            "tool_name" : tool_name,
            "arguments" : arguments,
            "description" : description,
        },
    )
    
    _WORKFLOWS_PATH.write_text(
        json.dumps(
            data,
            ensure_ascii = False,
            indent = 2,
        ),
        "utf-8",
    )
    
    return json.dumps(
        {
            "success" : True,
            "step_count" : len(
                recording["steps"],
            ),
        },
    )


def stop_workflow_recording() -> str:
    
    data = _read_workflows()
    
    recording = data.pop(
        "__recording__",
        None,
    )
    
    if not recording:
        
        return json.dumps(
            {
                "success" : False,
                "error" : "No workflow recording is active.",
            },
        )
    
    data[recording["name"]] = recording
    
    _WORKFLOWS_PATH.write_text(
        json.dumps(
            data,
            ensure_ascii = False,
            indent = 2,
        ),
        "utf-8",
    )
    
    return json.dumps(
        {
            "success" : True,
            "saved" : recording["name"],
            "step_count" : len(
                recording["steps"],
            ),
        },
    )


def list_tool_workflows() -> str:
    
    data = _read_workflows()
    
    return json.dumps(
        {
            "workflows" : [{
                "name" : k,
                "step_count" : len(
                    v.get(
                        "steps",
                        [],
                    ),
                ),
            } for k, v in data.items() if k != "__recording__"],
            "recording" : data.get(
                "__recording__",
            ),
        },
        ensure_ascii = False,
    )


def get_workflow_replay_plan(
    name : str,
) -> str:
    
    workflow = _read_workflows().get(
        name,
    )
    
    if not workflow:
        
        return json.dumps(
            {
                "success" : False,
                "error" : "Workflow not found.",
            },
        )
    
    return json.dumps(
        {
            "success" : True,
            "name" : name,
            "steps" : workflow["steps"],
            "note" : "This is a plan only; execute each step through its registered tool and normal approval flow.",
        },
        ensure_ascii = False,
    )


def delete_tool_workflow(
    name : str,
) -> str:
    
    data = _read_workflows()
    
    if name not in data or name == "__recording__":
        
        return json.dumps(
            {
                "success" : False,
                "error" : "Workflow not found.",
            },
        )
    
    del data[name]
    
    _WORKFLOWS_PATH.write_text(
        json.dumps(
            data,
            ensure_ascii = False,
            indent = 2,
        ),
        "utf-8",
    )
    
    return json.dumps(
        {
            "success" : True,
            "deleted" : name,
        },
    )


class YoutubeSearchModel(BaseModel):
    
    query : str = Field(
        min_length = 1,
        max_length = 300,
    )
    
    max_results : int = Field(
        default = 5,
        ge = 1,
        le = 15,
    )


def youtube_search(
    query : str,
    max_results : int = 5,
) -> str:
    
    url = "https://www.youtube.com/results?search_query=" + __import__(
        "urllib.parse",
        fromlist = [
            "quote_plus",
        ],
    ).quote_plus(
        query,
    )
    
    opened = webbrowser.open(
        url,
    )
    
    return json.dumps(
        {
            "success" : bool(
                opened,
            ),
            "search_url" : url,
            "requested_results" : max_results,
            "message" : "Opened YouTube search in default browser; results need browser inspection.",
        },
    )


class HealthLogModel(BaseModel):
    
    metric : str = Field(
        min_length = 2,
        max_length = 40,
        pattern = r"^[a-zA-Z][a-zA-Z0-9_]*$",
    )
    
    value : float
    
    unit : str = Field(
        default = "",
        max_length = 20,
    )
    
    recorded_date : str = Field(
        default = "",
        description = "YYYY-MM-DD; defaults to today",
    )


def log_health_reading(
    metric : str,
    value : float,
    unit : str = "",
    recorded_date : str = "",
) -> str:
    
    day = date.fromisoformat(
        recorded_date,
    ).isoformat() if recorded_date else date.today().isoformat()
    
    _HEALTH_PATH.parent.mkdir(
        parents = True,
        exist_ok = True,
    )
    
    with sqlite3.connect(
        _HEALTH_PATH,
    ) as connection:
        
        connection.execute(
            "CREATE TABLE IF NOT EXISTS readings (id INTEGER PRIMARY KEY, metric TEXT, value REAL, unit TEXT, day TEXT, created_at TEXT)",
        )
        
        connection.execute(
            "INSERT INTO readings(metric,value,unit,day,created_at) VALUES(?,?,?,?,?)",
            (metric, value, unit, day, datetime.now(
                timezone.utc,
            ).isoformat()),
        )
    
    return json.dumps(
        {
            "success" : True,
            "metric" : metric,
            "value" : value,
            "unit" : unit,
            "date" : day,
        },
    )


class HealthSummaryModel(BaseModel):
    
    days : int = Field(
        default = 7,
        ge = 1,
        le = 90,
    )


def get_health_summary(
    days : int = 7,
) -> str:
    
    _HEALTH_PATH.parent.mkdir(
        parents = True,
        exist_ok = True,
    )
    
    with sqlite3.connect(
        _HEALTH_PATH,
    ) as connection:
        
        connection.row_factory = sqlite3.Row
        
        connection.execute(
            "CREATE TABLE IF NOT EXISTS readings (id INTEGER PRIMARY KEY, metric TEXT, value REAL, unit TEXT, day TEXT, created_at TEXT)",
        )
        
        rows = connection.execute(
            "SELECT metric,value,unit,day FROM readings WHERE day >= date('now', ?) ORDER BY day DESC,id DESC",
            (f"-{days - 1} days", ),
        ).fetchall()
    
    return json.dumps(
        {
            "success" : True,
            "days" : days,
            "readings" : [dict(
                row,
            ) for row in rows],
        },
        ensure_ascii = False,
    )


class RunbookCreateModel(BaseModel):
    
    name : str = Field(
        min_length = 1,
        max_length = 80,
    )
    
    description : str = Field(
        default = "",
        max_length = 300,
    )
    
    steps_json : str = Field(
        min_length = 2,
        max_length = 10000,
        description = "JSON list of manual steps or {tool_name,arguments} entries",
    )


def _runbooks() -> dict:
    
    try:
        
        return json.loads(
            _RUNBOOK_PATH.read_text(
                "utf-8",
            ),
        )
    
    except FileNotFoundError:
        
        return {}


def create_runbook(
    name : str,
    description : str = "",
    steps_json : str = "[]",
) -> str:
    
    try:
        
        steps = json.loads(
            steps_json,
        )
        
        if not isinstance(
            steps,
            list,
        ) or len(
            steps,
        ) > 50:
            
            raise ValueError
    
    except (json.JSONDecodeError, ValueError):
        
        return json.dumps(
            {
                "success" : False,
                "error" : "steps_json must be a JSON list with at most 50 steps.",
            },
        )
    
    data = _runbooks()
    
    data[name] = {
        "name" : name,
        "description" : description,
        "steps" : steps,
    }
    
    _RUNBOOK_PATH.parent.mkdir(
        parents = True,
        exist_ok = True,
    )
    
    _RUNBOOK_PATH.write_text(
        json.dumps(
            data,
            ensure_ascii = False,
            indent = 2,
        ),
        "utf-8",
    )
    
    return json.dumps(
        {
            "success" : True,
            "name" : name,
            "step_count" : len(
                steps,
            ),
        },
    )


def list_runbooks() -> str:
    
    return json.dumps(
        {
            "runbooks" : [{
                "name" : name,
                "description" : item.get(
                    "description",
                    "",
                ),
                "step_count" : len(
                    item.get(
                        "steps",
                        [],
                    ),
                ),
            } for name, item in _runbooks().items()],
        },
        ensure_ascii = False,
    )


def get_runbook_dry_run(
    name : str,
) -> str:
    
    item = _runbooks().get(
        name,
    )
    
    if not item:
        
        return json.dumps(
            {
                "success" : False,
                "error" : "Runbook not found.",
            },
        )
    
    return json.dumps(
        {
            "success" : True,
            "dry_run" : True,
            "name" : name,
            "steps" : item["steps"],
            "note" : "Review this plan; execution is not automatic.",
        },
        ensure_ascii = False,
    )


class VerifyActionModel(BaseModel):
    
    limit : int = Field(
        default = 5,
        ge = 1,
        le = 20,
    )


def verify_recent_actions(
    limit : int = 5,
) -> str:
    
    history = json.loads(
        list_tool_actions(
            limit = limit,
        ),
    )
    
    return json.dumps(
        {
            "success" : True,
            "verification_scope" : "Recorded tool status only; no independent outcome check.",
            "actions" : history,
        },
        ensure_ascii = False,
    )


startToolWorkflowTool : StructuredTool = StructuredTool.from_function(
    func = start_workflow_recording,
    name = "start_tool_workflow_recording",
    args_schema = WorkflowNameModel,
    description = "Start recording a reusable sequence of tool names and JSON arguments.",
)

addToolWorkflowStepTool : StructuredTool = StructuredTool.from_function(
    func = add_workflow_step,
    name = "add_tool_workflow_step",
    args_schema = WorkflowStepModel,
    description = "Add one step to the active tool workflow recording.",
)

stopToolWorkflowRecordingTool : StructuredTool = StructuredTool.from_function(
    func = stop_workflow_recording,
    name = "stop_tool_workflow_recording",
    description = "Save the currently recorded reusable tool workflow.",
)

listToolWorkflowsTool : StructuredTool = StructuredTool.from_function(
    func = list_tool_workflows,
    name = "list_tool_workflows",
    description = "List saved tool workflow macros and their step counts.",
)

getWorkflowReplayPlanTool : StructuredTool = StructuredTool.from_function(
    func = get_workflow_replay_plan,
    name = "get_tool_workflow_replay_plan",
    args_schema = WorkflowNameModel,
    description = "Return a saved tool workflow plan. This tool does not execute steps; use normal registered tools and approvals.",
)

deleteToolWorkflowTool : StructuredTool = StructuredTool.from_function(
    func = delete_tool_workflow,
    name = "delete_tool_workflow",
    args_schema = WorkflowNameModel,
    description = "Delete a saved tool workflow macro.",
)

youtubeSearchTool : StructuredTool = StructuredTool.from_function(
    func = youtube_search,
    name = "youtube_search",
    args_schema = YoutubeSearchModel,
    description = "Open a YouTube search in the default browser.",
)

verifyRecentActionsTool : StructuredTool = StructuredTool.from_function(
    func = verify_recent_actions,
    name = "verify_recent_tool_actions",
    args_schema = VerifyActionModel,
    description = "Review recent recorded tool outcomes. Reports recorded status and does not claim independent verification.",
)

logHealthReadingTool : StructuredTool = StructuredTool.from_function(
    func = log_health_reading,
    name = "log_health_reading",
    args_schema = HealthLogModel,
    description = "Store a user-provided health reading locally. This is not a medical assessment or device sync.",
)

getHealthSummaryTool : StructuredTool = StructuredTool.from_function(
    func = get_health_summary,
    name = "get_health_reading_summary",
    args_schema = HealthSummaryModel,
    description = "Read locally logged health readings from the requested number of days.",
)

createRunbookTool : StructuredTool = StructuredTool.from_function(
    func = create_runbook,
    name = "create_runbook",
    args_schema = RunbookCreateModel,
    description = "Save an operational runbook as ordered manual/tool steps; does not execute them.",
)

listRunbooksTool : StructuredTool = StructuredTool.from_function(
    func = list_runbooks,
    name = "list_runbooks",
    description = "List saved operational runbooks.",
)

getRunbookDryRunTool : StructuredTool = StructuredTool.from_function(
    func = get_runbook_dry_run,
    name = "preview_runbook",
    args_schema = WorkflowNameModel,
    description = "Preview a runbook plan without executing any step.",
)
