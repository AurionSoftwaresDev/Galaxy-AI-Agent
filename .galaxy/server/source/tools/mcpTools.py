"""LangChain declarations for the locally allowlisted MCP integration."""

import asyncio
import json
import re

from langchain_core.tools import StructuredTool

from source.config.toolConfigurations.mcpConfig import MCP_MAX_APPROVAL_PREVIEW_CHARS
from source.models.toolModels.mcpModels import CallMCPToolModel, DiscoverMCPToolsModel
from source.security.permissionManager import PermissionManager
from source.tools.features.mcpIntegration import (
    _schema_summary,
    discover_server_tool_objects,
    get_server_approval_summary,
    invoke_server_tool,
    list_configured_servers,
    register_discovered_server_tools,
)

_SENSITIVE_ARGUMENT_KEY = re.compile(
    pattern = r"(?i)(secret|token|password|api.?key|credential|authorization)"
)


def _approval_preview(value, key=""):
    
    if _SENSITIVE_ARGUMENT_KEY.search(string = key):
        
        return "[redacted]"
    
    if isinstance(value, dict):
        
        return {
            str(object = item_key): _approval_preview(
                value = item,
                key = str(object = item_key))
            for item_key, item in value.items()
        }
    
    if isinstance(value, list):
        
        return [_approval_preview(value = item, key = key) for item in value[:30]]
    
    if isinstance(value, str):
        
        return value[:300]
    
    if isinstance(value, (int, float, bool)) or value is None:
        
        return value
    
    return str(object = value)[:300]


def list_mcp_servers() -> list[dict[str, str]]:
    
    try:
        
        return list_configured_servers()

    except (OSError, ValueError) as error:
        
        return [{"error" : str(error)}]


async def discover_mcp_tools(server_name : str) -> list[dict] | str:
    
    try:
        
        launch_summary = get_server_approval_summary(server_name)

    except (OSError, ValueError) as error:
        
        return f"MCP discovery failed: {error}"
    
    permission = PermissionManager(
        data = {
            "tool_name" : "discover_mcp_tools",
            "title" : "Start an allowlisted MCP server to inspect its tools",
            "details" : f"Server: {server_name}\nConfigured executable and arguments: {launch_summary}",
        }
    )
    
    if await asyncio.to_thread(permission.askPermission) is not True:
        
        return "MCP server discovery denied."
    
    try:
        
        discovered = await discover_server_tool_objects(server_name)
        schemas = _schema_summary(server_name, discovered)
        active_count = register_discovered_server_tools(server_name, discovered)

        # Rebuild the shared agent so the next turn can call discovered tools directly.
        from source.agent.agent import getLLMProviderModel, setNewAgentProvider

        setNewAgentProvider(getLLMProviderModel())

        return {
            "tools": schemas,
            "loaded_into_agent": True,
            "active_mcp_tool_count": active_count,
            "available_from_next_turn": True,
        }
        
    except Exception as error:
        
        return f"MCP discovery failed: {type(error).__name__}: {error}"


async def call_mcp_tool(server_name : str, tool_name : str, arguments : dict) -> str:
    
    try:
        
        launch_summary = get_server_approval_summary(server_name)
        
    except (OSError, ValueError) as error:
        
        return f"MCP tool call failed: {error}"
    
    preview = json.dumps(_approval_preview(arguments), ensure_ascii = False, default = str)
    
    if len(preview) > MCP_MAX_APPROVAL_PREVIEW_CHARS:
        
        preview = preview[:MCP_MAX_APPROVAL_PREVIEW_CHARS] + "…"
    
    permission = PermissionManager(
        data = {
            "tool_name" : "call_mcp_tool",
            "title" : "Run an external MCP tool",
            "details" : f"Server: {server_name}\nTool: {tool_name}\nArguments: {preview}\nConfigured executable and arguments: {launch_summary}",
        }
    )
    
    if await asyncio.to_thread(permission.askPermission) is not True:
        
        return "MCP tool call denied."
    
    try:
        
        return await invoke_server_tool(server_name, tool_name, arguments)

    except Exception as error:
        
        return f"MCP tool call failed: {type(error).__name__}: {error}"


listMCPServersTool : StructuredTool = StructuredTool.from_function(
    func = list_mcp_servers,
    name = "list_mcp_servers",
    description = "List locally configured and allowlisted MCP servers. This does not start them or reveal command arguments or credentials.",
)

discoverMCPToolsTool : StructuredTool = StructuredTool.from_function(
    coroutine = discover_mcp_tools,
    name = "discover_mcp_tools",
    description = "After user approval, discover tools from one locally allowlisted stdio or Streamable HTTP MCP server. Return their schemas and load compatible tools into the main agent for the next turn; each direct tool call still requires approval.",
    args_schema = DiscoverMCPToolsModel,
)
callMCPTool : StructuredTool = StructuredTool.from_function(
    coroutine = call_mcp_tool,
    name = "call_mcp_tool",
    description = "After user approval, invoke a tool advertised by an allowlisted MCP server. Discover the server's tools first and pass arguments matching its schema.",
    args_schema = CallMCPToolModel,
)
