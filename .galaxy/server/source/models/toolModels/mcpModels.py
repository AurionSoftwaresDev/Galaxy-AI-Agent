from pydantic import BaseModel, Field

from source.config.toolConfigurations.mcpConfig import (
    MCP_MAX_SERVER_NAME_LENGTH,
    MCP_MAX_TOOL_NAME_LENGTH,
    MCP_MIN_SERVER_NAME_LENGTH,
    MCP_MIN_TOOL_NAME_LENGTH,
)


class DiscoverMCPToolsModel(BaseModel):
    
    server_name : str = Field(
        min_length = MCP_MIN_SERVER_NAME_LENGTH,
        max_length = MCP_MAX_SERVER_NAME_LENGTH,
        description = "Name of an MCP server already present in the local allowlist.",
    )


class CallMCPToolModel(BaseModel):
    
    server_name : str = Field(
        min_length = MCP_MIN_SERVER_NAME_LENGTH,
        max_length = MCP_MAX_SERVER_NAME_LENGTH,
    )
    
    tool_name : str = Field(
        min_length = MCP_MIN_TOOL_NAME_LENGTH,
        max_length = MCP_MAX_TOOL_NAME_LENGTH,
    )
    
    arguments : dict = Field(
        default_factory = dict,
        description = "JSON object of arguments matching the tool schema returned by discover_mcp_tools.",
    )
