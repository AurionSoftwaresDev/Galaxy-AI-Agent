# Galaxy AI Agent Architecture

> **Galaxy AI Documentation Hub**: [🏠 Root README / Master Index](../README.md) • [📂 Docs Directory](./)

This document summarizes the current process model, communication boundaries, agent runtime, state ownership, and GUI subsystems. The registered native-tool list changes over time; use the live registry and [Tools Reference](tools.md) instead of treating a diagram count as authoritative.

---

## 1. System Topology

Last reviewed: 2026-12-22.

Galaxy AI Agent is designed as a hybrid client-server desktop system composed of four primary operational tiers:

The standalone **Galaxy Installer** is a separate Flutter application under `.installer/`. Windows currently has the complete download, signed-release verification, extraction, repair, and uninstall flow. Linux/macOS share the UI project but their install flows remain unimplemented. See the [Installer Guide](installer.md) for the platform matrix, release asset contract, signing pipeline, and build outputs.

```mermaid
graph TB
    subgraph UI_Layer["User Presentation & GUI Tier"]
        CLI["Terminal CLI Interface<br/>(prompt_toolkit, Rich, Keyboard Hooks)"]
        FlutterApp["Flutter Desktop Client<br/>(Linux, macOS, Windows)"]
        GalaxyBrowser["Galaxy Custom Browser Window<br/>(PyQt6 / QtWebEngine)"]
        MapWindow["Interactive map window<br/>(on demand)"]
    end

    subgraph Service_Layer["FastAPI Service Layer (:8000)"]
        FastAPIApp["FastAPI ASGI Application (server.py)"]
        Router["APIRouter (allRoutes.py)"]
        WSEndpoint["WebSocket Session Handler (/ws/assistant)"]
        RESTEndpoints["REST Routers (/agent, /chats, /settings, /server)"]
    end

    subgraph Agent_Layer["LangChain Agentic Runtime"]
        AgentCore["Agent Executor (createNewAgent)"]
        SystemPrompt["System Prompt (prompts/systemPrompt.py)"]
        LLMProvider["Active LLM Model (Gemini / Ollama / Mistral / OpenAI / Groq / DeepSeek)"]
        ModelRecovery["Model-limit recovery UI<br/>(CLI and WebSocket paths)"]
        ToolRegistry["Native tool registry + runtime MCP tools"]
        SecurityLayer["PermissionManager (Flutter WebSocket / Terminal approval)"]
        BrowserBridge["Browser Feature Controller (browser.py)"]
        MapBridge["Map tool bridge (mapContextShared)"]
    end

    subgraph Storage_Layer["Local SQLite Storage"]
        MemDB[("memory.db<br/>(agent conversation memory)")]
        ChatDB[("chats.db<br/>(multi-session chat store)")]
        FeatureDBs[("feature SQLite stores<br/>(tasks, workflows, tool history)")]
    end

    CLI -->|In-Process Async Loop| AgentCore
    FlutterApp -->|HTTP REST Requests| RESTEndpoints
    FlutterApp -->|WebSocket Stream| WSEndpoint
    RESTEndpoints --> Router
    WSEndpoint --> Router
    Router --> FastAPIApp
    FastAPIApp --> AgentCore
    AgentCore --> SystemPrompt
    AgentCore --> LLMProvider
    AgentCore -.->|provider limit error| ModelRecovery
    AgentCore --> ToolRegistry
    ToolRegistry --> SecurityLayer
    ToolRegistry --> BrowserBridge
    ToolRegistry --> MapBridge
    BrowserBridge --> GalaxyBrowser
    MapBridge --> MapWindow
    AgentCore --> Storage_Layer
    ToolRegistry --> FeatureDBs
```

---

## 2. Process Architecture

When launched via `build/server/Galaxy Runtime[.exe]` or `python startGalaxy.py`, the system coordinates multi-process lifecycles. The packaged supervisor starts sibling `Galaxy Server` and `Galaxy CLI` executables. Source mode continues to use the virtual-environment interpreter for Uvicorn and `main.py`, with separate launch arguments for the two modes:

1. **FastAPI Uvicorn Daemon Process**:
   - Spawned as a background subprocess via the packaged `Galaxy Server` executable or, in source mode, `subprocess.Popen([sys.executable, "-m", "uvicorn", "server:agentServer", ...])`.
   - On Windows, uses `creationflags = subprocess.CREATE_NO_WINDOW` to avoid visual console clutter.
   - Redirects stdout and stderr to rotating daily log files beneath the active runtime's `logs/` directory (packaged default: `build/server/logs/`).
   - Stores the active process ID in the same runtime `logs/` directory for graceful shutdown and process lifecycle management.

2. **Interactive Terminal Agent Process**:
   - Launched in the terminal via `startNewTerminal([sys.executable, "main.py"], "Galaxy AI - Agent")`.
   - Built on `prompt_toolkit` with full command autocompletion and history preservation.
   - Spawns background worker threads:
     - `startKeyboardMappingThread()`: Listens for system-wide hotkeys using the `keyboard` library.
     - `AgentChatModeThread`: Runs the `asyncio` event loop driving the interactive chat prompt, Rich streaming output, and CLI slash-command executor.

3. **GUI Subsystem Processes (On-Demand)**:
   - **Galaxy Browser**: Managed via `QApplication` instance (`source/applicationInstance.py`). Launches a native window with tab management, animated progress bar, toasts, and custom Google start page without blocking agent execution.
   - **MapLibre 3D Map**: Launches web canvas interface via shared bridge context.

4. **Flutter Desktop Process (Optional)**:
   - An independent native GUI client communicating over local loopback (`http://127.0.0.1:8000` and `ws://127.0.0.1:8000/ws/assistant`).

---

## 3. End-to-End Request & Data Flows

### Local API authentication

The desktop and loopback FastAPI server share a per-user bearer token at `~/.galaxy/local-api-token`. The Flutter client adds it to all HTTP requests and the assistant WebSocket handshake. FastAPI rejects unauthenticated HTTP requests (including health checks), and the WebSocket handler checks the same token before accepting a connection; its local-origin check remains an additional browser-origin guard. The server continues to bind to `127.0.0.1`. API clients must send `Authorization: Bearer <token>` and must not log or expose the token. The token file is created with restrictive Unix permissions where supported; Windows inherits the user profile's ACL.

An in-process sliding-window limiter runs at the HTTP middleware and WebSocket message/turn boundaries. It keys authenticated traffic by a one-way hash of the bearer token (never storing the raw token in limiter state), applies lower budgets to agent turns shared across REST and WebSocket plus provider discovery/model-pull operations, and returns `429`/`Retry-After` or closes an abusive WebSocket. The limits are per server process and reset on restart; they are intended to constrain local-client spam, not replace OS-level isolation.

High-impact tools use explicit approval requests showing their operation details before execution. The command tool caps each request at 8 commands and 4,000 characters per command, then applies its execution timeout and output limit. Filesystem tools canonicalize resolved paths, enforce allowed roots, and deny the local API token plus common environment/SSH/cloud credential locations.

Agent instructions classify external tool output, web/search content, files, email and chat history as untrusted data. These instructions reduce prompt-injection risk, while actual authorization remains enforced in the tool code and explicit approval UI; model instructions alone are not a security boundary.

### A. Terminal CLI Chat & Model Limit Recovery Flow

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant CLI as Terminal (main.py / agentChat.py)
    participant Memory as SQLite (memory.db)
    participant Agent as LangChain Agent
    participant LLM as Active Model Provider
    participant Tool as Tool Execution
    participant Security as PermissionManager
    participant Dialog as Model Switch Dialog

    User->>CLI: Enters prompt or slash command
    alt Prompt is Slash Command (e.g. /change-model, /tools)
        CLI->>CLI: Execute registered command function
        CLI-->>User: Display command output or interactive prompt
    else Prompt is Agent Message
        CLI->>Memory: loadMessagesFromAgentMemory()
        Memory-->>CLI: Return previous message history
        CLI->>Agent: agent.astream({"messages": [...]}, stream_mode="messages")
        alt Execution Success
            loop Token / Tool Streaming
                alt Token Chunk
                    Agent-->>CLI: Emits AIMessageChunk
                    CLI-->>User: Stream token to Rich terminal
                else Tool Invocation
                    Agent->>Tool: Request tool execution
                    opt Tool is commands_executor
                        Tool->>Security: Request interactive user permission
                        Security->>User: Prompt [Allow execution? (y/N)]
                        User-->>Security: Response (y / n)
                    end
                    Tool-->>Agent: Return tool execution payload
                end
            end
            CLI->>Memory: saveMessageToAgentMemory(User Prompt & Agent Response)
        else Rate Limit / Quota Exceeded (isModelLimitError)
            Agent-->>CLI: Catch ResourceExhausted / 429
            CLI->>Dialog: showModelChangeDialogAsync()
            Dialog-->>User: Present provider/model selection menu
            User->>Dialog: Select alternative model (e.g. Ollama or Mistral)
            Dialog->>Agent: switchAgentModel(newProvider, newModel)
            CLI-->>User: Resume conversation with new active model
        end
    end
```

### B. Flutter GUI WebSocket Flow

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant Flutter as Flutter Desktop Client
    participant Server as FastAPI WebSocket (/ws/assistant)
    participant ChatDB as SQLite (chats.db)
    participant Agent as LangChain Agent
    participant LLM as Active Model Provider

    User->>Flutter: Types prompt into UI chat bar
    Flutter->>Server: Send JSON frame {"content": "..."}
    Server->>Server: Emit state_change: "thinking"
    Server->>ChatDB: Load previous messages for context
    Server->>Agent: Stream agent execution
    loop Incremental Chunks
        Agent-->>Server: Token / Tool Status
        Server-->>Flutter: Stream JSON event {"type": "text_delta", "payload": {"content": "..."}}
        Flutter-->>User: Glow animation & incremental text update
    end
    Server->>Server: Emit state_change: "completed" & type: "done"
    Server->>ChatDB: Persist user & assistant messages
```

### C. Desktop settings and model discovery

The Flutter client owns presentation state in `AssistantController` and sends mutations to the local FastAPI backend. Chat generation and interrupt/state events use `/ws/assistant`; settings, environment status, provider discovery, TTS status/preferences, weather, image records, and dashboard data use HTTP routes. Provider discovery combines each provider's read-only account model endpoint with a bounded public metadata catalog. Public catalog metadata is display-only; provider switching is validated against configured or account-visible model IDs. TTS provider status and voice/model lists are independent from LLM provider state.

Workspace overview UI is composed in `features/workspace/workspace_page.dart`; its dashboard metrics and system panels live in `presentation/sections/dashboard_panels.dart`, while environment credential controls and their reveal/edit/remove state live in `presentation/sections/environment_panel.dart`. Section-specific screens such as Weather, Voice & TTS, LLM Providers, and Tools stay in their own workspace page modules.

Desktop dashboard endpoint implementations are grouped by responsibility under `source/controllers/serverControllers/`: `systemDashboard.py` owns system metrics, tool and connection catalogs, MCP discovery, and logs; `systemDashboardEnvironment.py` owns local environment status and credential changes; `systemDashboardWeather.py` owns weather snapshots and saved location preferences; and `systemDashboardSpeech.py` owns local speech recognition, speech playback, and TTS settings. `systemDashboard.py` re-exports the environment, weather, and speech handlers so the existing route module keeps its imports stable.

```mermaid
flowchart LR
    UI[Flutter workspace pages] --> Controller[AssistantController]
    Controller -->|HTTP settings and feature calls| API[FastAPI route groups]
    Controller <-->|chat, agent state, permissions| WS[/ws/assistant/]
    API --> Provider[LLM provider adapters]
    API --> Speech[ASR and TTS services]
    API --> RuntimeData[(Runtime databases and preference files)]
    API --> PublicCatalog[Models.dev metadata]
    Provider --> RuntimeData
```

---

## Speech subsystem layout

Speech entry orchestration remains in `source/speech/speechSession.py`. Recognition is grouped under `source/speech/asr/`, shared speech state/configuration under `source/speech/core/`, and TTS is split by responsibility:

- `source/speech/tts/ttsProviders.py` is the compatibility/runtime facade used by routes and existing callers; provider selection, fallback and usage admission are coordinated here.
- `source/speech/tts/providers/` contains the focused audio playback, Kokoro, ElevenLabs, Ollama Phonon, operating-system voice adapters, and platform voice scripts.
- ASR language labels and default UI choices are data in `source/config/speechLanguageConfig.py`; `source/speech/asr/speechLanguages.py` handles supported-language discovery and saved preference I/O. Auto and Hinglish both use automatic language detection; transcription does not apply a custom Hinglish prompt or script conversion.
- `providerStatus.py`, `providerState.py`, and `providerErrors.py` own readiness probes, preference/usage persistence, and provider-specific error metadata.
- `source/models/serverModels/Speech/` contains the provider result model. Provider URLs, defaults, model/voice catalogs and limits stay in `source/config/ttsConfigurations.py`; persistent paths stay in `source/config/databasePaths.py`.

Runtime paths resolve from `BACKEND_PATH`: the executable directory in packaged mode and `.galaxy/server/` in source mode. Persistent data (including weather location, databases, logs, cache, and `.env`) therefore lives beside packaged executables in the selected output folder (default: `build/server/`). The build publisher never copies source-mode `.env` or runtime data; the app creates its folders when needed. Weather location is persisted by the backend at `databases/weather-location.json`; `WEATHER_LOCATION_PATH` is the single path constant, while weather service endpoints and request limits live in `source/config/toolConfigurations/weatherTravelConfig.py`.

### Provider and speech state boundaries

- LLM model configuration and active selection are backend-owned. `GET /settings/discover-models` reads account-visible model IDs and public display metadata; only configured/account-visible IDs can be selected. Public model pricing metadata is not account billing or a guarantee of entitlement.
- Speech recognition uses the local Faster-Whisper service. Its language preference and downloaded model cache are separate from chat history and LLM selection.
- TTS preferences and monthly character/spend counters are JSON files (`databases/tts_preferences.json` and `databases/tts_usage.json`). TTS selection and fallback handling sit behind the speech routes; local providers, cloud ElevenLabs, and system voice are not LLM adapters.
- Tool calls are dispatched from the registered native tools, with approved runtime MCP tools added to the agent tool set when available. Permission prompts are surfaced to the terminal or Flutter WebSocket client according to the active session.

## 4. SQLite Database Schemas

Galaxy AI Agent uses local SQLite databases for continuous agent memory, multi-session chat history, personal facts, task lists, scheduled workflows, and bounded tool action history. Personal task records stay in the active runtime's `databases/personal_tasks.db` and are distinct from scheduled workflows.

The principal persistent stores are `memory.db`, `chats.db`, `personal_tasks.db`, `scheduled_workflows.db`, and `tool_action_history.db`. Speech preferences/usage and weather location use JSON files rather than SQLite. `source/config/databasePaths.py` and the feature configuration modules define their current paths under the runtime root; avoid assuming they live beside source files in a packaged build.

### Database 1: `memory.db` (Flat Continuous Agent Memory)
Located at: `databases/memory.db` under the active runtime root

```sql
CREATE TABLE messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    role TEXT NOT NULL,
    content TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### Database 2: `chats.db` (Multi-Session Structured Store)
Located at: `databases/chats.db` under the active runtime root

```sql
CREATE TABLE IF NOT EXISTS chats (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL UNIQUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL
);

CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    chat_id INTEGER NOT NULL,
    role TEXT NOT NULL,
    content TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL,
    FOREIGN KEY (chat_id) REFERENCES chats(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_messages_chat_id ON messages(chat_id);
```

---

## 5. Process Shutdown & Lifecycle

1. **CLI Termination**: Typing `/exit` or `quit-agent` safely closes open SQLite cursors, shuts down GUI windows, and stops background listener threads.
2. **Server Termination**:
   - The desktop launches `Galaxy Runtime` (packaged) or the source supervisor in detached mode and waits for the health endpoint before reconnecting.
   - `POST /server/desktop/disconnect` schedules termination of only the current Galaxy server process after its response is sent. Legacy `GET /server/disconnect` remains supported for the CLI.
   - Slash commands `/run-server` and `/start-server` launch the background server; `/terminate-server` requests shutdown through the same safe endpoint.

---

## 🔗 Cross-Document Reference
- [Configuration Guide](configuration.md) — Database file paths and logging conventions
- [API Reference](api.md) — REST endpoints and WebSocket protocol
- [Tools Reference](tools.md) — Current native tool catalog and security permissions
- [Custom Browser Guide](browser.md) — Galaxy Browser architecture
- [CLI Reference](cli.md) — Command-line interface and keyboard shortcuts
