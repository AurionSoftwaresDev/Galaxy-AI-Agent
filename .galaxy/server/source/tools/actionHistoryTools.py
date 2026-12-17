"""LangChain read-only tool for reviewing locally recorded tool actions."""

from langchain_core.tools import StructuredTool

from source.memory.toolActionHistory import list_tool_actions
from source.models.toolModels.actionHistoryModels import ListToolActionHistoryModel

listToolActionHistoryTool : StructuredTool = StructuredTool.from_function(
    func = list_tool_actions,
    name = "list_tool_action_history",
    description = "Review recent tool call names, redacted arguments, status, and duration. Sensitive content fields are not retained. History is stored locally and bounded to the configured record count.",
    args_schema = ListToolActionHistoryModel,
)
