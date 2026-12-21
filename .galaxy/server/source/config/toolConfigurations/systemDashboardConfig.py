"""Configuration and fixed values for local desktop dashboard endpoints."""

import re

from source.config.RootPaths import ROOT_PATH

SYSTEM_DASHBOARD_ENV_FILE = ROOT_PATH / ".env"
SYSTEM_DASHBOARD_ALLOWED_CLIENTS = frozenset(
{
        "127.0.0.1",
        "::1",
        "localhost",
        "testclient"
    }
)
SYSTEM_DASHBOARD_LOG_MAX_LINES : int = 200
SYSTEM_DASHBOARD_LOG_MAX_BYTES : int = 8_000_000
SYSTEM_DASHBOARD_LOG_LINE_MAX_CHARS : int = 1200
SYSTEM_DASHBOARD_TOOL_DESCRIPTION_MAX_CHARS : int = 1200
SYSTEM_DASHBOARD_SPEECH_MAX_BYTES : int = 8 * 1024 * 1024
SYSTEM_DASHBOARD_SPEECH_MAX_SECONDS : int = 120

SYSTEM_DASHBOARD_PHONE_STATUS : dict[str, str | bool] = {
    "supported" : False,
    "paired" : False,
    "message" : "Phone pairing is not implemented in this backend yet.",
}

SYSTEM_DASHBOARD_ENV_SECTIONS : dict[str, tuple[str, tuple[str,...]]] = {
    "AI providers" : (
        "provider",
        (
            "GOOGLE_API_KEY",
            "OPENAI_API_KEY",
            "MISTRAL_API_KEY",
            "GROQ_API_KEY",
            "DEEPSEEK_API_KEY",
        ),
    ),
    "Email" : (
        "email",
        (
            "SMTP_SERVER_HOST",
            "SMTP_PORT",
            "SMTP_SENDER_EMAIL",
            "SMTP_SENDER_PASSWORD",
            "IMAP_SERVER_HOST",
            "IMAP_SERVER_PORT",
            "IMAP_USERNAME",
            "IMAP_PASSWORD",
        ),
    ),
    "Calendar" : (
        "calendar",
        (
            "GOOGLE_CALENDAR_CLIENT_ID",
            "GOOGLE_CALENDAR_CLIENT_SECRET",
            "GOOGLE_CALENDAR_REFRESH_TOKEN",
        ),
    ),
    "Weather and travel" : (
        "travel",
        (
            "TOMTOM_TRAFFIC_API_KEY",
        )
    ),
    "Voice and TTS" : (
        "speech",
        (
            "ELEVENLABS_API_KEY",
        )
    ),
    "MCP" : (
        "mcp",
        (
            "MCP_REMOTE_AUTHORIZATION",
        ),
    ),
}

SYSTEM_DASHBOARD_EDITABLE_ENV_KEYS = frozenset(
    key for _, keys in SYSTEM_DASHBOARD_ENV_SECTIONS.values() for key in keys
)
SYSTEM_DASHBOARD_SECRET_ENV_KEYS = frozenset(
    key for _, keys in SYSTEM_DASHBOARD_ENV_SECTIONS.values() for key in keys
    if any(
        token in key
        for token in ("KEY", "PASSWORD", "SECRET", "TOKEN", "AUTHORIZATION")
    )
)
SYSTEM_DASHBOARD_SECRET_LOG_PATTERN = r"(?i)(api[_ -]?key|access[_ -]?token|password|passwd|secret|authorization)\s*[:=]\s*\S+"
SYSTEM_DASHBOARD_SECRET_LOG_REGEX = re.compile(pattern = SYSTEM_DASHBOARD_SECRET_LOG_PATTERN)
SYSTEM_DASHBOARD_TOOL_CATEGORIES = {
    "file" : "Files",
    "folder" : "Files",
    "archive" : "Files",
    "mcp" : "MCP",
    "calendar" : "Calendar",
    "email" : "Email",
    "weather" : "Weather & travel",
    "route" : "Weather & travel",
    "traffic" : "Weather & travel",
    "browser" : "Browser",
    "map" : "Maps",
    "memory" : "Memory",
    "workflow" : "Workflows",
    "image" : "Images",
    "search" : "Research",
    "web" : "Research",
    "system" : "System",
    "desktop" : "Desktop",
    "time" : "System",
}
