"""Local desktop dashboard endpoints for system usage, logs, weather, and env setup."""

import inspect
import json
import os
import platform
import socket
import threading
import time
from datetime import datetime

import psutil
from fastapi import HTTPException, Request
from pydantic import TypeAdapter

from source.config.LogPaths import AGENT_LOGS_PATH, SERVER_LOGS_PATH
from source.config.RootPaths import ROOT_PATH
from source.config.toolConfigurations.systemDashboardConfig import (
    SYSTEM_DASHBOARD_ALLOWED_CLIENTS,
    SYSTEM_DASHBOARD_LOG_LINE_MAX_CHARS,
    SYSTEM_DASHBOARD_LOG_MAX_BYTES,
    SYSTEM_DASHBOARD_LOG_MAX_LINES,
    SYSTEM_DASHBOARD_PHONE_STATUS,
    SYSTEM_DASHBOARD_SECRET_LOG_REGEX,
    SYSTEM_DASHBOARD_TOOL_CATEGORIES,
    SYSTEM_DASHBOARD_TOOL_DESCRIPTION_MAX_CHARS,
)
from source.controllers.serverControllers.systemDashboardEnvironment import (
    environment_status,
    migrate_legacy_credentials,
    remove_environment_value,
    reveal_environment_value,
    update_environment_value,
)
from source.controllers.serverControllers.systemDashboardSpeech import (
    speak_speech_response,
    speech_language_preferences,
    speech_playback_activity,
    stop_speech_response,
    transcribe_speech_audio,
    tts_status,
    update_speech_language,
    update_tts_credential,
    update_tts_settings,
)
from source.controllers.serverControllers.systemDashboardWeather import (
    update_weather_location_preference,
    weather_location_preference,
    weather_snapshot,
)
from source.models.serverModels.systemDashboardModels import (
    MCPDiscoveryRequest,
)
from source.utils.logger import logger

_NETWORK_SAMPLE_LOCK = threading.Lock()
_PREVIOUS_NETWORK_SAMPLE : tuple[
    float,
    int,
    int
] | None = None
_SECRET_LINE = SYSTEM_DASHBOARD_SECRET_LOG_REGEX


def _require_local_client(
    request : Request,
) -> None:

    host = request.client.host if request.client else ""

    if host not in SYSTEM_DASHBOARD_ALLOWED_CLIENTS:

        raise HTTPException(
            status_code = 403,
            detail = "Desktop dashboard is available only locally.",
        )


def tools_catalog(
    request : Request,
) -> dict:

    _require_local_client(
        request,
    )

    from source.agent.agentTools import AGENT_TOOLS
    from source.tools.features.mcpIntegration import get_registered_mcp_agent_tools

    catalog = []

    all_tools = [
        *AGENT_TOOLS,
        *get_registered_mcp_agent_tools(),
    ]

    for tool in all_tools:

        name = str(
            getattr(
                tool,
                "name",
                "tool",
            ),
        )

        description = str(
            getattr(
                tool,
                "description",
                "",
            )
                          or "",
        )[:SYSTEM_DASHBOARD_TOOL_DESCRIPTION_MAX_CHARS]

        schema = getattr(
            tool,
            "args_schema",
            None,
        )

        try:

            input_schema = schema.model_json_schema() if schema else {}

        except Exception:

            input_schema = {}

        output_schema = {}

        try:

            output_model = getattr(
                tool,
                "output_schema",
                None,
            )

            if output_model is None:

                output_model = getattr(
                    tool,
                    "response_schema",
                    None,
                )

            if hasattr(
                output_model,
                "model_json_schema",
            ):

                output_schema = output_model.model_json_schema()

            elif isinstance(
                output_model,
                dict,
            ):

                output_schema = output_model

        except Exception:

            output_schema = {}

        # LangChain's generated output model can expose only a title when a
        # tool returns a primitive (most often str). Preserve the declared
        # return type so the catalog reports the actual output contract.
        output_function = getattr(
            tool,
            "func",
            None,
        ) or getattr(
            tool,
            "coroutine",
            None,
        )

        try:

            return_annotation = inspect.signature(
                output_function,
            ).return_annotation if output_function is not None else inspect.Signature.empty

            has_declared_shape = any(
                key in output_schema
                for key in (
                    "type",
                    "properties",
                    "items",
                    "anyOf",
                    "oneOf",
                    "allOf",
                    "$ref",
                )
            )

            if (
                not has_declared_shape
                and return_annotation is not inspect.Signature.empty
            ):

                declared_schema = TypeAdapter(
                    return_annotation,
                ).json_schema()

                if isinstance(
                    declared_schema,
                    dict,
                ):

                    output_schema = {
                        **declared_schema,
                        **output_schema,
                    }

            if output_schema and not any(
                key in output_schema
                for key in (
                    "type",
                    "properties",
                    "items",
                    "anyOf",
                    "oneOf",
                    "allOf",
                    "$ref",
                )
            ):

                output_schema["type"] = "string"

        except Exception:

            if output_schema and not any(
                key in output_schema
                for key in (
                    "type",
                    "properties",
                    "items",
                    "anyOf",
                    "oneOf",
                    "allOf",
                    "$ref",
                )
            ):

                output_schema["type"] = "string"

        response_mode = str(
            getattr(
                tool,
                "response_format",
                "content",
            ),
        )

        category = next(
            (label
             for key, label in SYSTEM_DASHBOARD_TOOL_CATEGORIES.items() if key in name.casefold()),
            "Assistant",
        )

        catalog.append(
            {
                "name" : name,
                "description" : description,
                "category" : category,
                "source" : "MCP" if name.startswith(
                    "mcp_",
                ) else "Galaxy",
                "input_schema" : input_schema,
                "output_schema" : output_schema,
                "response_mode" : response_mode,
            },
        )

    return {
        "tools" : catalog,
        "count" : len(
            catalog,
        ),
    }


def connection_status(
    request : Request,
) -> dict:

    _require_local_client(
        request,
    )

    from source.tools.features.mcpIntegration import (
        get_registered_mcp_agent_tools,
        list_configured_servers,
    )

    try:

        servers = list_configured_servers()

    except (OSError, ValueError):

        servers = []

    active = get_registered_mcp_agent_tools()

    for server in servers:

        prefix = f"mcp_{server['name'][:16]}_"

        server["loaded_tool_count"] = sum(
            str(
            getattr(
                tool,
                "name",
                "",
            ),
        ).startswith(
            prefix,
        ) for tool in active)

    return {
        "mcp" : {
            "configured" : servers,
            "active_tool_count" : len(
                active,
            ),
        },
        "phone" : {
            "supported" : False,
            "paired" : False,
            "message" : SYSTEM_DASHBOARD_PHONE_STATUS["message"],
        },
    }


async def discover_mcp_server(
    payload : MCPDiscoveryRequest,
    request : Request,
) -> dict:

    _require_local_client(
        request,
    )

    from source.tools.features.mcpIntegration import (
        discover_server_tool_objects,
        register_discovered_server_tools,
    )

    try:

        tools = await discover_server_tool_objects(
            payload.server_name,
        )

        count = register_discovered_server_tools(
            payload.server_name,
            tools,
        )

        from source.agent.agent import getLLMProviderModel, setNewAgentProvider

        setNewAgentProvider(
            getLLMProviderModel(),
        )

        return {
            "success" : True,
            "server_name" : payload.server_name,
            "discovered_count" : len(
                tools,
            ),
            "active_tool_count" : count,
        }

    except Exception as error:

        raise HTTPException(
            status_code = 502,
            detail = f"MCP discovery failed: {type(error).__name__}",
        ) from error


def system_usage(
    request : Request,
) -> dict:

    global _PREVIOUS_NETWORK_SAMPLE

    _require_local_client(
        request,
    )

    memory = psutil.virtual_memory()

    disk = psutil.disk_usage(
        str(
            ROOT_PATH.anchor or ROOT_PATH,
        ),
    )

    process = psutil.Process()

    counters = psutil.net_io_counters()

    sampled_at = time.monotonic()

    with _NETWORK_SAMPLE_LOCK:

        previous = _PREVIOUS_NETWORK_SAMPLE

        _PREVIOUS_NETWORK_SAMPLE = (
            sampled_at,
            counters.bytes_sent,
            counters.bytes_recv,
        )

    elapsed = sampled_at - previous[0] if previous else 0.0

    network_rate = {
        "sent_bytes_per_second" : round(
            (counters.bytes_sent - previous[1]) / elapsed,
        ) if elapsed > 0 else 0,
        "received_bytes_per_second" : round(
            (counters.bytes_recv - previous[2]) / elapsed,
        ) if elapsed > 0 else 0,
        "total_bytes_sent" : counters.bytes_sent,
        "total_bytes_received" : counters.bytes_recv,
    }

    cpu_frequency = psutil.cpu_freq()

    interface_addresses = psutil.net_if_addrs()

    interfaces = [{
        "name" : name,
        "is_up" : stats.isup,
        "speed_mbps" : stats.speed,
        "addresses" : [
            address.address for address in interface_addresses.get(
            name,
            [],
        )
            if address.family in {
            socket.AF_INET,
            socket.AF_INET6,
        }
        ],
    } for name, stats in psutil.net_if_stats().items() if name.casefold() not in {
        "lo",
        "loopback",
    }]

    try:

        import GPUtil

        gpu_information = [{
            "name" : gpu.name,
            "load_percent" : round(
                number = gpu.load * 100,
                ndigits = 1,
            ),
            "memory_total_mb" : gpu.memoryTotal,
            "memory_used_mb" : gpu.memoryUsed,
            "temperature_celsius" : gpu.temperature,
        } for gpu in GPUtil.getGPUs()]

    except Exception:

        gpu_information = []

    uname = platform.uname()

    return {
        "timestamp" : datetime.now().astimezone().isoformat(
            timespec = "seconds",
        ),
        "system" : {
            "hostname" : socket.gethostname(),
            "operating_system" : uname.system,
            "os_release" : uname.release,
            "os_version" : uname.version,
            "architecture" : uname.machine,
            "uptime_seconds" : max(
                0,
                int(
                    time.time() - psutil.boot_time(),
                ),
            ),
            "process_count" : len(
                psutil.pids(),
            ),
        },
        "processor" : {
            "name" : uname.processor or platform.processor() or "Unknown",
            "physical_cores" : psutil.cpu_count(
                logical = False,
            ),
            "logical_cores" : psutil.cpu_count(
                logical = True,
            ),
            "frequency_mhz" : round(
                number = cpu_frequency.current,
                ndigits = 1,
            ) if cpu_frequency else None,
            "usage_percent" : psutil.cpu_percent(
                interval = None,
            ),
            "per_core_usage_percent" : psutil.cpu_percent(
                interval = None,
                percpu = True,
            ),
        },
        "memory" : {
            "used_bytes" : memory.used,
            "available_bytes" : memory.available,
            "total_bytes" : memory.total,
            "percent" : memory.percent,
        },
        "disk" : {
            "mount" : ROOT_PATH.anchor or str(
                object = ROOT_PATH,
            ),
            "used_bytes" : disk.used,
            "free_bytes" : disk.free,
            "total_bytes" : disk.total,
            "percent" : disk.percent,
        },
        "network" : {
            **network_rate,
            "interfaces" : interfaces,
        },
        "gpu" : gpu_information,
        "process" : {
            "memory_bytes" : process.memory_info().rss,
            "threads" : process.num_threads(),
        },
    }


def _redact_log_line(
    line : str,
) -> str:

    return _SECRET_LINE.sub(
        lambda match: f"{match.group(1)}=[REDACTED]",
        line,
    ).strip()


def read_recent_logs(
    request : Request,
    source : str = "agent",
    limit : int = 100,
) -> dict:

    _require_local_client(
        request,
    )

    if source not in {
        "agent",
        "server",
    }:

        raise HTTPException(
            status_code = 400,
            detail = "Log source must be agent or server.",
        )

    limit = max(
        1,
        min(
            limit,
            SYSTEM_DASHBOARD_LOG_MAX_LINES,
        ),
    )

    directory = AGENT_LOGS_PATH if source == "agent" else SERVER_LOGS_PATH

    files = (
        sorted(
            directory.glob(
                "*.log",
            ),
            key = lambda item: item.stat().st_mtime,
            reverse = True,
        )
        if directory.exists() else []
    )

    if not files:

        return {
            "source" : source,
            "file" : None,
            "lines" : [],
        }

    target = files[0].resolve()

    if (
        target.parent != directory.resolve() or
        target.stat().st_size > SYSTEM_DASHBOARD_LOG_MAX_BYTES
    ):

        raise HTTPException(
            status_code = 413,
            detail = "The latest log exceeds the dashboard size limit.",
        )

    try:

        lines = target.read_text(
            encoding = "utf-8",
            errors = "replace",
        ).splitlines()[-limit:]

    except OSError as error:

        raise HTTPException(
            status_code = 500,
            detail = "Could not read the latest log.",
        ) from error

    return {
        "source" : source,
        "file" : target.name,
        "lines" : [_redact_log_line(
            line,
        )[:SYSTEM_DASHBOARD_LOG_LINE_MAX_CHARS] for line in lines],
    }


