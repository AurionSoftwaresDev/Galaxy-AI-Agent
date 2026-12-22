from pydantic import BaseModel, Field


class ListGoogleTaskListsModel(BaseModel):
    
    limit : int = Field(
        default = 20,
        ge = 1,
        le = 50,
    )


class ListGoogleTasksModel(BaseModel):
    
    task_list_id : str = Field(
        default = "@default",
        min_length = 1,
        max_length = 200,
    )
    
    include_completed : bool = False
    
    limit : int = Field(
        default = 25,
        ge = 1,
        le = 100,
    )


class CreateGoogleTaskModel(BaseModel):
    
    title : str = Field(
        min_length = 1,
        max_length = 200,
    )
    
    notes : str = Field(
        default = "",
        max_length = 1_000,
    )
    
    due_date : str = Field(
        default = "",
        max_length = 40,
        description = "Optional ISO date (YYYY-MM-DD) or timezone-aware ISO date-time.",
    )
    
    task_list_id : str = Field(
        default = "@default",
        min_length = 1,
        max_length = 200,
    )


class UpdateGoogleTaskModel(BaseModel):
    
    task_id : str = Field(
        min_length = 1,
        max_length = 200,
    )
    
    task_list_id : str = Field(
        default = "@default",
        min_length = 1,
        max_length = 200,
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
        description = "ISO date or timezone-aware ISO date-time; an empty string clears it.",
    )


class SetGoogleTaskStatusModel(BaseModel):
    
    task_id : str = Field(
        min_length = 1,
        max_length = 200,
    )
    
    task_list_id : str = Field(
        default = "@default",
        min_length = 1,
        max_length = 200,
    )
    
    completed : bool = True


class DeleteGoogleTaskModel(BaseModel):
    
    task_id : str = Field(
        min_length = 1,
        max_length = 200,
    )
    
    task_list_id : str = Field(
        default = "@default",
        min_length = 1,
        max_length = 200,
    )
