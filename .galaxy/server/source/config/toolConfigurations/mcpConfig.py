import os
import re

from source.config.databasePaths import DATABASES_ROOT_PATH

MCP_CONFIG_PATH = DATABASES_ROOT_PATH / "mcp_servers.json"
MCP_MAX_CONFIG_BYTES = 64 * 1024
MCP_MAX_SERVERS = 20
MCP_MAX_TOOLS_PER_SERVER = 100
MCP_MAX_SCHEMA_CHARS = 20_000
MCP_MAX_RESULT_CHARS = 8_000
MCP_TOOL_CALL_TIMEOUT_SECONDS = 60
MCP_MIN_SERVER_NAME_LENGTH = 1
MCP_MAX_SERVER_NAME_LENGTH = 48
MCP_MIN_TOOL_NAME_LENGTH = 1
MCP_MAX_TOOL_NAME_LENGTH = 128
MCP_MAX_ARGUMENTS = 64
MCP_MAX_ARGUMENT_LENGTH = 2_000
MCP_MAX_ENV_ENTRIES = 64
MCP_MAX_ENV_VALUE_LENGTH = 4_000
MCP_MAX_HTTP_HEADERS = 32
MCP_HTTP_ALLOWED_HOSTS = frozenset(
    host.strip().casefold()
    for host in os.getenv(
        key = "MCP_HTTP_ALLOWED_HOSTS",
        default = "",
    ).split(sep = ",")
    if host.strip()
)
MCP_MAX_APPROVAL_PREVIEW_CHARS = 1_000
MCP_MAX_SCHEMA_DESCRIPTION_CHARS = 1_000
MCP_MAX_COMMAND_LENGTH = 512
MCP_MAX_APPROVAL_SUMMARY_CHARS = 1_000

MCP_SERVER_NAME_PATTERN = re.compile(
    pattern = rf"^[A-Za-z0-9_-]{{{MCP_MIN_SERVER_NAME_LENGTH},{MCP_MAX_SERVER_NAME_LENGTH}}}$",
)
MCP_TOOL_NAME_PATTERN = re.compile(
    pattern = rf"^[A-Za-z0-9_.-]{{{MCP_MIN_TOOL_NAME_LENGTH},{MCP_MAX_TOOL_NAME_LENGTH}}}$",  
)

MCP_ENV_KEY_PATTERN = re.compile(
    pattern = r"^[A-Za-z_][A-Za-z0-9_]*$",
)

MCP_HTTP_HEADER_PATTERN = re.compile(
    pattern = r"^[A-Za-z0-9-]{1,100}$",
)

MCP_SENSITIVE_HEADER_PATTERN = re.compile(
    pattern = r"(?i)(authorization|token|secret|api.?key|credential)",
)

MCP_ENV_REFERENCE_PATTERN = re.compile(
    pattern = r"^\$\{([A-Za-z_][A-Za-z0-9_]*)\}$",
)
MCP_SECRET_ARGUMENT_PATTERN = re.compile(
    pattern = r"(?i)(api.?key|access.?token|password|secret|credential)=|\b[A-Za-z0-9_-]{32,}\b",
)
