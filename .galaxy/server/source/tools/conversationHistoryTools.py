"""LangChain tools for searching prior local chat sessions."""

from langchain_core.tools import StructuredTool

from source.models.toolModels.conversationHistoryModels import (
    SearchConversationHistoryModel,
)
from source.tools.features.conversationHistory import searchConversationHistory

searchConversationHistoryTool : StructuredTool = StructuredTool.from_function(
    func = searchConversationHistory,
    name = "search_conversation_history",
    description = (
        "Search the user's saved local chat sessions for a phrase or topic. "
        "Use when asked what was discussed or decided in a previous Galaxy chat. "
        "Returns only a small, redacted snippet with the chat title and date; "
        "it does not modify history."
    ),
    args_schema = SearchConversationHistoryModel,
)
