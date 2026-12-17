from pydantic import BaseModel, Field


class ListRecentEmailsModel(BaseModel):
    
    mailbox : str = Field(default = "INBOX", min_length = 1, max_length = 100)
    
    unread_only : bool = True
    
    subject_contains : str | None = Field(default = None, max_length = 200)
    
    limit : int = Field(default = 10, ge = 1, le = 25)
