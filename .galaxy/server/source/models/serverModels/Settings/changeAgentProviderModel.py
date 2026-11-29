from pydantic import BaseModel


class ChangeAgentProviderModel(BaseModel):

    provider : str
    model : str | None = None