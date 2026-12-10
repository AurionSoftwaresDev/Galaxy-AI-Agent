from pydantic import BaseModel


class AgentRequestModel(BaseModel):
    prompt: str
    chat_id: int | None = None
