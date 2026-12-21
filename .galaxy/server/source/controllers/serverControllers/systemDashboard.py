"""Local desktop dashboard endpoints for system usage, logs, weather, and env setup."""

import asyncio
import io
import json
import os
import platform
import socket
import threading
import time
import wave
from datetime import datetime

import psutil
from dotenv import dotenv_values, set_key
from fastapi import HTTPException, Request

from source.config.databasePaths import DATABASES_ROOT_PATH, WEATHER_LOCATION_PATH
from source.config.LogPaths import AGENT_LOGS_PATH, SERVER_LOGS_PATH
from source.config.RootPaths import ROOT_PATH
from source.config.toolConfigurations.systemDashboardConfig import (
    SYSTEM_DASHBOARD_ALLOWED_CLIENTS,
    SYSTEM_DASHBOARD_EDITABLE_ENV_KEYS,
    SYSTEM_DASHBOARD_ENV_FILE,
    SYSTEM_DASHBOARD_ENV_SECTIONS,
    SYSTEM_DASHBOARD_LOG_LINE_MAX_CHARS,
    SYSTEM_DASHBOARD_LOG_MAX_BYTES,
    SYSTEM_DASHBOARD_LOG_MAX_LINES,
    SYSTEM_DASHBOARD_PHONE_STATUS,
    SYSTEM_DASHBOARD_SECRET_ENV_KEYS,
    SYSTEM_DASHBOARD_SECRET_LOG_REGEX,
    SYSTEM_DASHBOARD_SPEECH_MAX_BYTES,
    SYSTEM_DASHBOARD_SPEECH_MAX_SECONDS,
    SYSTEM_DASHBOARD_TOOL_CATEGORIES,
    SYSTEM_DASHBOARD_TOOL_DESCRIPTION_MAX_CHARS,
)
from source.models.serverModels.systemDashboardModels import (
    EnvironmentValueUpdate,
    EnvironmentValueRequest,
    MCPDiscoveryRequest,
    SpeechLanguageUpdate,
    SpeechSynthesisRequest,
    TTSCredentialUpdate,
    TTSSettingsUpdate,
    WeatherLocationPreferenceUpdate,
)
from source.tools.features.weatherTravel import get_weather_and_air_quality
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


def environment_status(
    request : Request,
) -> dict:

    _require_local_client(
        request,
    )
    
    # Refresh presence from the active runtime .env without returning secrets.
    file_values = dotenv_values(
        str(
            SYSTEM_DASHBOARD_ENV_FILE,
        ),
    )

    return {
        "restart_required_after_update" : True,
        "groups" : [{
            "name" : label,
            "items" : [{
                "name" : key,
                "configured" : bool(
                    str(
                        os.getenv(
                            key,
                        ) or file_values.get(
                            key,
                        ) or "",
                    ).strip(),
                ),
                "secret" : key in SYSTEM_DASHBOARD_SECRET_ENV_KEYS,
            } for key in keys],
        } for label, keys in SYSTEM_DASHBOARD_ENV_SECTIONS.values()],
    }


def update_environment_value(
    payload : EnvironmentValueUpdate,
    request : Request,
) -> dict:

    _require_local_client(
        request,
    )

    if payload.name not in SYSTEM_DASHBOARD_EDITABLE_ENV_KEYS:

        raise HTTPException(
            status_code = 400,
            detail = "This environment setting is not editable here.",
        )

    value = payload.value

    if any(ord(
        character,
    ) < 32 and character not in "\t" for character in value):

        raise HTTPException(
            status_code = 400,
            detail = "Environment values cannot contain control characters.",
        )

    if payload.name in SYSTEM_DASHBOARD_SECRET_ENV_KEYS and not value.strip():

        raise HTTPException(
            status_code = 400,
            detail = "Secret values cannot be blank.",
        )

    try:

        SYSTEM_DASHBOARD_ENV_FILE.parent.mkdir(
            parents = True,
            exist_ok = True,
        )

        set_key(
            str(
                SYSTEM_DASHBOARD_ENV_FILE,
            ),
            payload.name,
            value,
            quote_mode = "always",
        )

        os.environ[payload.name] = value

    except (OSError, UnicodeError) as error:

        raise HTTPException(
            status_code = 500,
            detail = "Could not save the environment setting.",
        ) from error

    return {
        "success" : True,
        "name" : payload.name,
        "configured" : bool(
            value.strip(),
        ),
        "restart_required" : True,
        "value_returned" : False,
    }


def reveal_environment_value(payload: EnvironmentValueRequest, request: Request) -> dict:
    _require_local_client(request)
    if payload.name not in SYSTEM_DASHBOARD_EDITABLE_ENV_KEYS:
        raise HTTPException(status_code=400, detail="Unknown environment setting.")
    values = dotenv_values(str(SYSTEM_DASHBOARD_ENV_FILE))
    value = str(os.getenv(payload.name) or values.get(payload.name) or "")
    return {"name": payload.name, "value": value, "configured": bool(value.strip())}


def remove_environment_value(payload: EnvironmentValueRequest, request: Request) -> dict:
    _require_local_client(request)
    if payload.name not in SYSTEM_DASHBOARD_EDITABLE_ENV_KEYS:
        raise HTTPException(status_code=400, detail="Unknown environment setting.")
    try:
        values = dotenv_values(str(SYSTEM_DASHBOARD_ENV_FILE))
        values.pop(payload.name, None)
        SYSTEM_DASHBOARD_ENV_FILE.write_text(
            "".join(f'{key}="{value}"\n' for key, value in values.items() if value is not None),
            encoding="utf-8",
        )
        os.environ.pop(payload.name, None)
    except OSError as error:
        raise HTTPException(status_code=500, detail="Could not remove the environment setting.") from error
    return {"success": True, "name": payload.name, "configured": False, "restart_required": True}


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


async def weather_snapshot(
    request : Request,
    location : str,
) -> dict:

    _require_local_client(
        request,
    )

    place = " ".join(
        location.split(),
    )

    if not place or len(
        place,
    ) > 120:

        raise HTTPException(
            status_code = 400,
            detail = "Enter a location of 1–120 characters.",
        )

    import anyio

    try:

        return json.loads(
            await anyio.to_thread.run_sync(
                get_weather_and_air_quality,
                place,
                3,
            ),
        )

    except (ValueError, TypeError) as error:

        raise HTTPException(
            status_code = 502,
            detail = "Weather provider returned an invalid response.",
        ) from error


def weather_location_preference(
    request : Request,
) -> dict:

    _require_local_client(
        request,
    )

    if not WEATHER_LOCATION_PATH.exists():
        
        return {
            "success" : True,
            "location" : None,
        }

    try:
        
        payload = json.loads(
            WEATHER_LOCATION_PATH.read_text(
                encoding = "utf-8",
            ),
        )
        
        preference = WeatherLocationPreferenceUpdate.model_validate(
            payload,
        )

    except (OSError, json.JSONDecodeError, ValueError, TypeError) as error:
        
        logger.warning(
            "Saved weather location could not be read: %s",
            type(
                error,
            ).__name__,
        )
        
        return {
            "success" : False,
            "location" : None,
            "status" : "invalid_saved_location",
        }

    return {
        "success" : True,
        "location" : preference.model_dump(
            exclude_none = True,
        ),
    }


def update_weather_location_preference(
    request : Request,
    preference : WeatherLocationPreferenceUpdate,
) -> dict:

    _require_local_client(
        request,
    )

    if preference.mode == "place" and not (
        preference.query or
        ""
    ).strip():
        
        raise HTTPException(
            status_code = 422,
            detail = "A city or place is required.",
        )

    if preference.mode == "device" and (
        preference.latitude is None or
        preference.longitude is None
    ):
        
        raise HTTPException(
            status_code = 422,
            detail = "Device coordinates are required.",
        )

    payload = preference.model_dump(
        exclude_none = True,
    )
    
    temporary_path = WEATHER_LOCATION_PATH.with_name(
        f"{WEATHER_LOCATION_PATH.name}.{os.getpid()}.tmp",
    )

    try:
        
        DATABASES_ROOT_PATH.mkdir(
            parents = True,
            exist_ok = True,
        )
        
        temporary_path.write_text(
            json.dumps(
                payload,
                ensure_ascii = False,
                indent = 2,
            ),
            encoding = "utf-8",
        )
        
        temporary_path.replace(
            WEATHER_LOCATION_PATH,
        )

    except OSError as error:
        
        try:
            
            temporary_path.unlink(
                missing_ok = True,
            )
        
        except OSError:
            
            pass
        
        logger.exception(
            "Could not save the weather location preference",
        )
        
        raise HTTPException(
            status_code = 500,
            detail = "Could not save the weather location on the backend.",
        ) from error

    return {
        "success" : True,
        "location" : payload,
    }


async def transcribe_speech_audio(
    request : Request,
    language : str | None = None,
) -> dict:
    
    """Transcribe a short WAV recording locally for the desktop voice UI."""

    _require_local_client(
        request,
    )

    chunks : list[bytes] = []

    size = 0

    async for chunk in request.stream():

        size += len(
            chunk,
        )

        if size > SYSTEM_DASHBOARD_SPEECH_MAX_BYTES:

            raise HTTPException(
                status_code = 413,
                detail = "Voice recording is too large.",
            )

        chunks.append(
            chunk,
        )

    if not chunks:

        raise HTTPException(
            status_code = 400,
            detail = "Voice recording is empty.",
        )

    config = None

    try:

        from source.speech.asr.speechLanguages import (
            getSpeechLanguagePreference,
            isSupportedSpeechLanguage,
        )
        from source.speech.asr.transcriber import transcribe
        from source.speech.core.speechConfig import loadSpeechConfig

        config = loadSpeechConfig()

        selectedLanguage = language or getSpeechLanguagePreference()

        if not isSupportedSpeechLanguage(
            selectedLanguage,
        ):

            raise HTTPException(
                status_code = 422,
                detail = "Selected speech language is not supported.",
            )

        with wave.open(
            io.BytesIO(
                b"".join(
                    chunks,
                ),
            ),
            "rb",
        ) as recording:

            if (
                recording.getnchannels() != 1 or
                recording.getsampwidth() != 2 or
                recording.getcomptype() != "NONE"
            ):

                raise HTTPException(
                    status_code = 415,
                    detail = "Voice recording must be mono, 16-bit PCM WAV.",
                )

            if recording.getframerate() != config.sampleRate:

                raise HTTPException(
                    status_code = 415,
                    detail = f"Voice recording must use a {config.sampleRate} Hz sample rate.",
                )

            frame_count = recording.getnframes()

            duration = frame_count / max(
                recording.getframerate(),
                1,
            )

            if duration <= 0 or duration > SYSTEM_DASHBOARD_SPEECH_MAX_SECONDS:

                raise HTTPException(
                    status_code = 413,
                    detail = f"Voice recording must be shorter than {SYSTEM_DASHBOARD_SPEECH_MAX_SECONDS} seconds.",
                )

            pcm = recording.readframes(
                frame_count,
            )

        import numpy

        audio = numpy.frombuffer(
            pcm,
            dtype = "<i2",
        ).astype(
            "float32",
        ) / 32768.0

        from source.speech.asr.transcriber import SpeechModelUnavailableError

        try:

            transcript = await asyncio.to_thread(
                transcribe,
                audio,
                config,
                selectedLanguage,
            )

        except SpeechModelUnavailableError as error:

            raise HTTPException(
                status_code = 503,
                detail = str(
                    error,
                ),
            ) from error

        return {
            "text" : transcript.text,
            "language" : transcript.language,
            "language_preference" : selectedLanguage,
            "language_probability" : transcript.languageProbability,
            "duration_seconds" : transcript.durationSeconds,
        }

    except HTTPException:

        raise

    except (wave.Error, EOFError, ValueError) as error:

        raise HTTPException(
            status_code = 400,
            detail = "Could not read the WAV voice recording.",
        ) from error

    except Exception as error:

        logger.exception(
            "Local speech transcription failed: %s",
            error,
        )

        raise HTTPException(
            status_code = 503,
            detail = "Local speech recognition is unavailable. Check the speech dependencies and model setup.",
        ) from error


def speech_language_preferences(
    request : Request,
) -> dict:
    
    """Return the saved language mode and languages supported by local Whisper."""

    _require_local_client(
        request,
    )

    from source.speech.asr.speechLanguages import (
        getSpeechLanguagePreference,
        speechLanguageOptions,
    )

    return {
        "language" : getSpeechLanguagePreference(),
        "languages" : speechLanguageOptions(),
        "default" : "hinglish",
    }


def update_speech_language(
    request : Request,
    payload : SpeechLanguageUpdate,
) -> dict:
    
    """Persist the desktop's local speech language selection."""

    _require_local_client(
        request,
    )

    from source.speech.asr.speechLanguages import (
        isSupportedSpeechLanguage,
        saveSpeechLanguagePreference,
        speechLanguageOptions,
    )

    if not isSupportedSpeechLanguage(
        payload.language,
    ):

        raise HTTPException(
            status_code = 422,
            detail = "Selected speech language is not supported.",
        )

    language = saveSpeechLanguagePreference(
        payload.language,
    )

    return {
        "success" : True,
        "language" : language,
        "languages" : speechLanguageOptions(),
    }


async def speak_speech_response(
    request : Request,
    payload : SpeechSynthesisRequest,
) -> dict:
    
    """Play an agent response through the selected provider and local fallbacks."""

    _require_local_client(
        request,
    )

    from source.speech.core.speechConfig import loadSpeechConfig
    from source.speech.tts.ttsProviders import speak

    config = loadSpeechConfig()

    if not config.ttsEnabled:

        raise HTTPException(
            status_code = 503,
            detail = "Text-to-speech is disabled by SPEECH_TTS_ENABLED.",
        )

    try:

        result = await asyncio.to_thread(
            speak,
            payload.text,
            config,
        )

        if not result.success:

            raise HTTPException(
                status_code = 503,
                detail = result.message,
            )

        return {
            "success" : True,
            "provider" : result.provider,
            "fallback" : result.fallback,
            "message" : result.message,
        }

    except HTTPException:

        raise

    except Exception as error:

        logger.exception(
            "Local desktop speech output failed: %s",
            error,
        )

        raise HTTPException(
            status_code = 500,
            detail = "Could not play the agent response through the selected speech provider.",
        ) from error


def tts_status(
    request : Request,
) -> dict:
    
    """Read provider readiness, selection, monthly usage and configured limits."""

    _require_local_client(
        request,
    )

    from source.speech.core.speechConfig import loadSpeechConfig
    from source.speech.tts.ttsProviders import getStatus

    return getStatus(
        loadSpeechConfig(),
    )


def update_tts_settings(
    request : Request,
    payload : TTSSettingsUpdate,
) -> dict:
    
    """Save the user's independent TTS provider and usage-limit settings."""

    _require_local_client(
        request,
    )

    from source.speech.tts.ttsProviders import updateSettings

    try:

        return updateSettings(
            payload.model_dump(
                exclude_unset = True,
                exclude_none = True,
            ),
        )

    except (ValueError, TypeError) as error:

        raise HTTPException(
            status_code = 422,
            detail = str(
                error,
            ),
        ) from error


def update_tts_credential(
    request : Request,
    payload : TTSCredentialUpdate,
) -> dict:
    
    """Store an ElevenLabs key without returning or logging its value."""

    _require_local_client(
        request,
    )

    value = payload.elevenlabs_api_key.strip()

    if not value or "\n" in value or "\r" in value:

        raise HTTPException(
            status_code = 422,
            detail = "Enter a valid ElevenLabs API key.",
        )

    SYSTEM_DASHBOARD_ENV_FILE.parent.mkdir(
        parents = True,
        exist_ok = True,
    )

    set_key(
        str(
            SYSTEM_DASHBOARD_ENV_FILE,
        ),
        "ELEVENLABS_API_KEY",
        value,
        quote_mode = "always",
    )

    os.environ["ELEVENLABS_API_KEY"] = value

    from source.speech.tts.ttsProviders import invalidateProviderStatusCache

    invalidateProviderStatusCache()

    return {
        "success" : True,
        "configured" : True,
        "name" : "ELEVENLABS_API_KEY",
    }


def stop_speech_response(
    request : Request,
) -> dict:
    
    """Request cancellation of the active local TTS playback process."""

    _require_local_client(
        request,
    )

    from source.speech.tts.ttsProviders import stopPlayback

    return {
        "success" : True,
        "was_speaking" : stopPlayback(),
    }


def speech_playback_activity(
    request : Request,
) -> dict:
    
    """Expose local playback level and spectrum for the desktop voice visualizer."""

    _require_local_client(
        request,
    )

    from source.speech.core.speechState import getPlaybackMetrics

    return getPlaybackMetrics()
