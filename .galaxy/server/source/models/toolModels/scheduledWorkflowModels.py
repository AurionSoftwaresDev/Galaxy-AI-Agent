from typing import Literal

from pydantic import BaseModel, Field


class CreateScheduledWorkflowModel(BaseModel):
    
    workflow : str = Field(
        min_length = 1,
        max_length = 4_000,
        description = "A plain-language task plan to review and run later."
    )
    
    run_at : str = Field(
        description = "Timezone-aware ISO 8601 date-time, for example 2027-01-05T09:00:00+05:30."
    )
    
    recurrence : Literal["once", "daily", "weekly"] = Field(default = "once")

    timezone_name : str | None = Field(default = None, max_length = 64, description = "Optional IANA timezone such as Asia/Kolkata, used to preserve local time across daylight-saving changes.")


class ListScheduledWorkflowsModel(BaseModel):
    
    status : Literal["all", "scheduled", "paused", "cancelled", "completed"] = "all"
    
    limit : int = Field(default = 20, ge = 1, le = 50)


class ScheduledWorkflowIdModel(BaseModel):
    
    workflow_id : int = Field(gt = 0)


class ListScheduledWorkflowRunsModel(BaseModel):

    workflow_id : int | None = Field(default = None, gt = 0)

    limit : int = Field(default = 20, ge = 1, le = 50)
