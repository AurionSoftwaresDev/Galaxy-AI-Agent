# Galaxy AI Agent Architecture

> **Galaxy AI Documentation Hub**: [🏠 Root README / Master Index](../README.md) • [📂 Docs Directory](./)

This document provides a comprehensive technical overview of the software architecture of Galaxy AI Agent, including process models, communication boundaries, agent runtime loops, state management, and dedicated GUI subsystems.

---

## 1. System Topology

Galaxy AI Agent is designed as a hybrid client-server desktop system composed of four primary operational tiers:

```mermaid
graph TB
    subgraph UI_Layer["User Presentation & GUI Tier"]
        CLI["Terminal CLI Interface<br/>(prompt_toolkit, Rich, Keyboard Hooks)"]
        FlutterApp["Flutter Desktop Client<br/>(Linux, macOS, Windows)"]
        GalaxyBrowser["Galaxy Custom Browser Window<br/>(PyQt6 / QtWebEngine)"]
        MapWindow["Interactive 3D Map Window<br/>(MapLibre GL JS)"]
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
        ModelSwitcher["Model Switcher & Quota Watcher (modelChangeDialog)"]
        ToolRegistry["Tool Registry (46 Agent Tools)"]
        SecurityLayer["PermissionManager (Flutter WebSocket / Terminal approval)"]
        BrowserBridge["Browser Feature Controller (browser.py)"]
        MapBridge["MapLibre GL JS Bridge (mapContextShared)"]
    end

    subgraph Storage_Layer["Local SQLite Storage"]
        MemDB[("memory.db<br/>(Flat Continuous Message Log)")]
        ChatDB[("chats.db<br/>(Relational Multi-Session Store)")]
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
    LLMProvider --> ModelSwitcher
    AgentCore --> ToolRegistry
    ToolRegistry --> SecurityLayer
    ToolRegistry --> BrowserBridge
    ToolRegistry --> MapBridge
    BrowserBridge --> GalaxyBrowser
    MapBridge --> MapWindow
    AgentCore --> Storage_Layer
```

---

## 2. Process Architecture

When launched via `build/server/server_cli_launcher[.exe]` or `python startGalaxy.py`, the system coordinates multi-process lifecycles. The packaged supervisor starts sibling `galaxy_server_runtime` and `galaxy_cli_runtime` executables. Source mode continues to use the virtual-environment interpreter for Uvicorn and `main.py`, with separate launch arguments for the two modes:

1. **FastAPI Uvicorn Daemon Process**:
   - Spawned as a background subprocess via the packaged `galaxy_server_runtime` executable or, in source mode, `subprocess.Popen([sys.executable, "-m", "uvicorn", "server:agentServer", ...])`.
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

---

## Speech subsystem layout

Speech entry orchestration remains in `source/speech/speechSession.py`. Recognition is grouped under `source/speech/asr/`, shared speech state/configuration under `source/speech/core/`, and TTS is split by responsibility:

- `source/speech/tts/ttsProviders.py` is the compatibility/runtime facade used by routes and existing callers; provider selection, fallback and usage admission are coordinated here.
- `source/speech/tts/providers/` contains the focused audio playback, Kokoro, ElevenLabs, Ollama Phonon, operating-system voice adapters, and platform voice scripts.
- ASR language labels, default UI choices, and the Hinglish recognition prompt are data in `source/config/speechLanguageConfig.py`; `source/speech/asr/speechLanguages.py` handles supported-language discovery and saved preference I/O. This keeps the expandable language map out of the runtime module.
- `providerStatus.py`, `providerState.py`, and `providerErrors.py` own readiness probes, preference/usage persistence, and provider-specific error metadata.
- `source/models/serverModels/Speech/` contains the provider result model. Provider URLs, defaults, model/voice catalogs and limits stay in `source/config/ttsConfigurations.py`; persistent paths stay in `source/config/databasePaths.py`.

Runtime paths resolve from `BACKEND_PATH`: the executable directory in packaged mode and `.galaxy/server/` in source mode. Persistent data (including weather location, databases, logs, cache, and `.env`) therefore lives beside packaged executables in the selected output folder (default: `build/server/`). The build publisher never copies source-mode `.env` or runtime data; the app creates its folders when needed. Weather location is persisted by the backend at `databases/weather-location.json`; `WEATHER_LOCATION_PATH` is the single path constant, while weather service endpoints and request limits live in `source/config/toolConfigurations/weatherTravelConfig.py`.

## 4. SQLite Database Schemas

Galaxy AI Agent utilizes dual local SQLite databases to balance unpartitioned CLI memory with structured multi-session chat history.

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
   - The desktop launches `server_cli_launcher` (packaged) or the source supervisor in detached mode and waits for the health endpoint before reconnecting.
   - `POST /server/desktop/disconnect` schedules termination of only the current Galaxy server process after its response is sent. Legacy `GET /server/disconnect` remains supported for the CLI.
   - Slash commands `/run-server` and `/start-server` launch the background server; `/terminate-server` requests shutdown through the same safe endpoint.

---

## 🔗 Cross-Document Reference
- [Configuration Guide](configuration.md) — Database file paths and logging conventions
- [API Reference](api.md) — REST endpoints and WebSocket protocol
- [Tools Reference](tools.md) — All 46 native tools and security permissions
- [Custom Browser Guide](browser.md) — Galaxy Browser architecture
- [CLI Reference](cli.md) — Command-line interface and keyboard shortcuts
