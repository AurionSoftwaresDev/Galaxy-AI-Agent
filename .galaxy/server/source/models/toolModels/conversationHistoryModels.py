from pydantic import BaseModel, Field

from source.config.toolConfigurations.conversationHistoryConfig import (
    CONVERSATION_HISTORY_DEFAULT_LIMIT,
    CONVERSATION_HISTORY_MAX_LIMIT,
    CONVERSATION_HISTORY_MAX_QUERY_CHARACTERS,
)


class SearchConversationHistoryModel(BaseModel):
    
    query : str = Field(
        min_length = 1,
        max_length = CONVERSATION_HISTORY_MAX_QUERY_CHARACTERS,
        description = "Words or a phrase to find in saved chat titles and messages.",
    )
    
    limit : int = Field(
        default = CONVERSATION_HISTORY_DEFAULT_LIMIT,
        ge = 1,
        le = CONVERSATION_HISTORY_MAX_LIMIT,
        description = "Maximum number of matching messages to return.",
    )
