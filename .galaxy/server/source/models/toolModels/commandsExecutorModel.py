from pydantic import BaseModel, Field


class CommandExecutorInputModel(BaseModel):

    commands : list[str] = Field(description = "Commands to execute sequentially in the system shell.")

    dry_run : bool = Field(
        default = False,
        description = "Return the exact command plan without requesting approval or executing it."
    )
