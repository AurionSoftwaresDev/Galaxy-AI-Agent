from typing import Literal

from pydantic import BaseModel, Field


class CreatePersonalTaskModel(BaseModel):
    
    title : str = Field(
        min_length = 1,
        max_length = 200,
        description = "Short action to remember in the user's personal task list.",
    )
    
    notes : str = Field(
        default = "",
        max_length = 1_000,
        description = "Optional context for this task.",
    )
    
    due_date : str = Field(
        default = "",
        max_length = 40,
        description = "Optional ISO date (YYYY-MM-DD) or ISO date-time. Leave empty when no clear due date was given.",
    )
    
    priority : Literal[
        "high",
        "normal",
        "low"
    ] = "normal"


class ListPersonalTasksModel(BaseModel):
    
    status : Literal[
        "open",
        "completed",
        "all"
    ] = "open"
    
    search : str = Field(
        default = "",
        max_length = 200,
        description = "Optional words to find in task titles or notes.",
    )
    
    limit : int = Field(
        default = 20,
        ge = 1,
        le = 50,
    )


class UpdatePersonalTaskModel(BaseModel):
    
    task_id : int = Field(
        gt = 0,
        description = "ID returned by list_personal_tasks.",
    )
    
    title : str | None = Field(
        default = None,
        min_length = 1,
        max_length = 200,
    )
    
    notes : str | None = Field(
        default = None,
        max_length = 1_000,
    )
    
    due_date : str | None = Field(
        default = None,
        max_length = 40,
        description = "ISO date or date-time; pass an empty string to clear the due date.",
    )
    
    priority : Literal[
        "high",
        "normal",
        "low"
    ] | None = None


class SetPersonalTaskStatusModel(BaseModel):
    
    task_id : int = Field(
        gt = 0,
        description = "ID returned by list_personal_tasks.",
    )
    
    completed : bool = Field(
        default = True,
        description = "True marks the task complete; false reopens it.",
    )


class DeletePersonalTaskModel(BaseModel):
    
    task_id : int = Field(
        gt = 0,
        description = "ID returned by list_personal_tasks.",
    )
