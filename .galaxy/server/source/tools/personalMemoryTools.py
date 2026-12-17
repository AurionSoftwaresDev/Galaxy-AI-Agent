"""LangChain declarations and descriptions for personal-memory tools."""

from langchain_core.tools import StructuredTool

from source.models.toolModels.personalMemoryModels import (
    ForgetPersonalMemoryModel,
    ListPersonalMemoriesModel,
    RememberPersonalFactModel,
    SearchPersonalMemoryModel,
)
from source.security.permissionManager import PermissionManager
from source.tools.features.personalMemory import forget, recent, remember, search


def remember_personal_fact(
    content : str,
    category : str = "general",
    tags : list[str] | None = None
) -> str:

    try:

        result = remember(content, category, tags)

        return f"Memory {result['status']}: id={result['id']}, category={result['category']}."

    except ValueError as error:

        return str(object = error)


def search_personal_memory(query : str, limit : int = 8) -> list[dict]:

    return search(query, limit)


def list_personal_memories(limit : int = 10) -> list[dict]:

    return recent(limit)


def forget_personal_memory(memory_id : int) -> str:

    permission = PermissionManager(
        data = {
            "tool_name" : "forget_personal_memory",
            "title" : "Remove a saved personal memory",
            "details" : f"Permanently delete saved memory id={memory_id}.",
        }
    )

    if permission.askPermission() is not True:

        return "Memory deletion denied."

    return "Memory deleted." if forget(memory_id) else "No memory found with that ID."


rememberMemoryTool : StructuredTool = StructuredTool.from_function(
    func = remember_personal_fact,
    name = "remember_personal_fact",
    description = "Save a concise personal fact or preference only when the user explicitly asks you to remember it. Credentials and likely secrets are rejected.",
    args_schema = RememberPersonalFactModel,
)

searchMemoryTool : StructuredTool = StructuredTool.from_function(
    func = search_personal_memory,
    name = "search_personal_memory",
    description = "Search the user's local long-term memory before answering questions that may rely on previously saved facts or preferences.",
    args_schema = SearchPersonalMemoryModel,
)

listMemoryTool : StructuredTool = StructuredTool.from_function(
    func = list_personal_memories,
    name = "list_personal_memories",
    description = "List the most recently updated saved memories so the user can review them.",
    args_schema = ListPersonalMemoriesModel,
)

forgetMemoryTool : StructuredTool = StructuredTool.from_function(
    func = forget_personal_memory,
    name = "forget_personal_memory",
    description = "Delete one saved memory by its ID. Always show the exact ID and request user approval before deletion.",
    args_schema = ForgetPersonalMemoryModel,
)
