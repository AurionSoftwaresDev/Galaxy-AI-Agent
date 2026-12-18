# Galaxy AI Agent — Master Documentation & Project Hub

An extensible, cross-platform personal AI desktop agent and local server ecosystem built with **FastAPI**, **LangChain**, and **Flutter Desktop**. Galaxy AI integrates a local agent runtime with multi-provider LLM support (Google Gemini, local Ollama, Mistral AI, and OpenAI), **45 native tools for operating-system automation, image generation, search, geospatial, browser, personal memory and conversation history, MCP integrations, scheduled workflow management, action history, reversible file moves, and read-only email and calendar metadata**, interactive permission guards, persistent SQLite session memory, and real-time streaming WebSocket communication.

> **Single-Source Documentation Control**: This root `README.md` serves as the central connection hub for the entire project. All technical guides in [`docs/`](docs/) are cataloged, summarized, and directly linked from this file, with reverse navigation breadcrumbs in every document.

---

## 📑 Central Documentation Hub & Master Index

Eliminate manual file checks with this single-source documentation map. Every guide in `docs/` is indexed below with its scope, target audience, and direct section links:

| # | Guide | Primary Focus | Key Sections & Direct Topics |
|---|---|---|---|
| 1 | [**Architecture Guide**](docs/architecture.md) | System Topology & Dataflow | • [System Topology](docs/architecture.md#1-system-topology)<br/>• [Process Model](docs/architecture.md#2-process-architecture)<br/>• [LangChain ReAct Runtime](docs/architecture.md#3-end-to-end-request--data-flows)<br/>• [SQLite Schema (`memory.db` & `chats.db`)](docs/architecture.md#4-sqlite-database-schemas)<br/>• [Shutdown Protocol](docs/architecture.md#5-process-shutdown--lifecycle) |
| 2 | [**Installation Guide**](docs/installation.md) | Prerequisites & OS Packages | • [System Requirements](docs/installation.md#1-system-requirements)<br/>• [Platform Dependencies (Ubuntu/Debian/Arch/Fedora/macOS/Windows)](docs/installation.md#2-platform-specific-dependencies)<br/>• [One-Command Build with `build.cpp`](docs/installation.md#3-setup--project-run-one-command-build-with-buildcpp)<br/>• [Running Binaries](docs/installation.md#4-running-the-project-binaries)<br/>• [Health Verification](docs/installation.md#5-verification--health-check) |
| 3 | [**Configuration Guide**](docs/configuration.md) | Environment Variables & Paths | • [**Direct API Key Generator Links**](docs/configuration.md#quick-direct-links--generate--copy-api-keys)<br/>• [LLM Credentials (`GOOGLE_API_KEY`, `MISTRAL_API_KEY`)](docs/configuration.md#1-environment-variables-env)<br/>• [Network Ports (`AGENT_SERVER_RUNNING_PORT`)](docs/configuration.md#network--server-configuration)<br/>• [SMTP Credentials & App Passwords](docs/configuration.md#smtp-email-configuration-optional-for-send_email-tool)<br/>• [Browser Constants](docs/configuration.md#2-browser--gui-configurations)<br/>• [SQLite File Paths & Log Stores](docs/configuration.md#3-sqlite-database-configuration) |
| 4 | [**REST & WebSocket API**](docs/api.md) | HTTP & Streaming Contracts | • [Health Check (`GET /health`)](docs/api.md#2-health--status)<br/>• [Single Turn Agent (`POST /agent/generate`)](docs/api.md#3-agent-execution-endpoints)<br/>• [WebSocket Streaming (`ws://.../ws/assistant`)](docs/api.md#4-websocket-assistant-controller)<br/>• [Chat Session Management (`/chats/*`)](docs/api.md#5-chat-session-management-chats)<br/>• [Dynamic Provider & Model Switching (`/settings/*`)](docs/api.md#6-provider--settings-endpoints-settings)<br/>• [Server Disconnect (`GET /server/disconnect`)](docs/api.md#7-server-lifecycle-termination-server) |
| 5 | [**CLI & Hotkeys**](docs/cli.md) | Terminal Interface & Hotkeys | • [Startup Arguments (`server=true`, `agent=true`)](docs/cli.md#1-startup-arguments-startgalaxy)<br/>• [Interactive Terminal Agent (`prompt_toolkit`)](docs/cli.md#2-interactive-terminal-agent-interface)<br/>• [14 Terminal Slash Commands (`/help`, `/tools`, `/change-model`, etc.)](docs/cli.md#3-built-in-slash-commands-14-commands)<br/>• [Global Shortcuts (`Ctrl+Shift+L`, `Ctrl+Alt+Q`, `Ctrl+Alt+R`, `Ctrl+Alt+Shift+C`)](docs/cli.md#5-global-keyboard-shortcuts) |
| 6 | [**Agent & LLM Engine**](docs/agent.md) | ReAct Loop, Providers & Memory | • [LangChain `create_agent` Mechanics](docs/agent.md#1-agent-engine--react-loop)<br/>• [Provider Abstraction (Gemini, Ollama, Mistral, OpenAI)](docs/agent.md#2-multi-provider-llm-system)<br/>• [Dynamic Model Switcher & Quota Fallback](docs/agent.md#3-dynamic-model-switching--rate-limit-recovery)<br/>• [Dual SQLite Storage Architecture](docs/agent.md#4-dual-memory-architecture) |
| 7 | [**45 Native Tools & Security**](docs/tools.md) | Tool Catalog & Security Guards | • [Complete 45-Tool Catalog Matrix](docs/tools.md#1-tool-catalog-summary)<br/>• [Filesystem & Archive Tools (9 Tools)](docs/tools.md#file-system-tools)<br/>• [Geospatial Tools (4 Tools)](docs/tools.md#map--geospatial-tools-maplibre-gl-js)<br/>• [Dedicated Browser Tools (3 Tools)](docs/tools.md#browser-tools-galaxy-custom--system)<br/>• [Interactive `PermissionManager` Guard](docs/tools.md#3-permission-manager--interactive-guard) |
| 8 | [**Galaxy Custom Browser**](docs/browser.md) | PyQt6 / QtWebEngine Subsystem | • [Browser Window & WebEngine Page](docs/browser.md#1-browser-subsystem-architecture)<br/>• [Progressive Line & Animated Toasts](docs/browser.md#2-key-capabilities--user-experience)<br/>• [Tool Integration (`open_own_galaxy_custom_browser`)](docs/browser.md#3-tool-specifications--usage)<br/>• [Configuration & Keyboard Shortcuts](docs/browser.md#4-configuration--styling) |
| 9 | [**Interactive Map Tools**](docs/map_tools.md) | MapLibre GL JS Integration | • [MapLibre GL JS Architecture](docs/map_tools.md#1-map-architecture)<br/>• [Visualization Modes (Globe, Terrain, 3D Buildings)](docs/map_tools.md#2-visualization-modes--themes)<br/>• [Camera Navigation & Coordinate Markers](docs/map_tools.md#3-tool-signatures--usage)<br/>• [Great-Circle Distance Calculations](docs/map_tools.md#4-calculate_coordinate_distance_on_map) |
| 10 | [**Build & Packaging**](docs/build.md) | Unified C++ Builder & Release | • [Build Architecture Pipeline](docs/build.md#1-build-architecture)<br/>• [The C++ Builder (`tools/builder/build.cpp`)](docs/build.md#2-the-unified-c-builder-toolsbuilder)<br/>• [Nuitka Server Compilation (`buildServer.sh/bat`)](docs/build.md#3-server-packaging-buildserversh--buildserverbat)<br/>• [Flutter Desktop Release Bundling (`buildAgent.sh/bat`)](docs/build.md#4-client-packaging-buildagentsh--buildagentbat)<br/>• [Running Project Binaries](docs/build.md#5-running-the-project-output) |
| 11 | [**Troubleshooting**](docs/troubleshooting.md) | Error Diagnostics & FAQs | • [Missing API Key Exception (Code 404)](docs/troubleshooting.md#1-environment--api-key-errors)<br/>• [Model Quota & Rate Limit Exhaustion (429)](docs/troubleshooting.md#2-model-quota--rate-limit-exhaustion-http-429--resourceexhausted)<br/>• [Platform `ctypes.windll` Workaround](docs/troubleshooting.md#3-platform--os-quirks)<br/>• [Port 8000 Already in Use Fix](docs/troubleshooting.md#4-network--port-conflicts)<br/>• [Ollama Connection Diagnostics](docs/troubleshooting.md#5-local-ollama-provider-issues)<br/>• [Browser & Map GUI Display Diagnostics](docs/troubleshooting.md#7-galaxy-browser--map-gui-display-diagnostics) |
| 12 | [**Desktop UI Guide**](docs/desktop-ui.md) | Flutter Workspace & Interaction Guide | • [Workspace Layout & Responsive Panels](docs/desktop-ui.md#workspace-layout)<br/>• [Tools, Search, Categories & Schemas](docs/desktop-ui.md#tools)<br/>• [MCP & Environment Panels](docs/desktop-ui.md#tools)<br/>• [Activity, Voice, Chat & Themes](docs/desktop-ui.md#workspace-screens) |

---

## 🔍 Developer Quick Lookup Matrix

Use this matrix to instantly jump to the exact document for common tasks without searching through directories:

| I want to... | Reference Document & Direct Section |
|---|---|
| **Build everything with a single command** | [Setup & One-Command Build](#setup--project-run-one-command-build) & [`docs/build.md`](docs/build.md#2-the-unified-c-builder-toolsbuilder) |
| **Generate or copy API keys for `.env` (Gemini, Mistral, SMTP)** | [Google AI Studio Keys](https://aistudio.google.com/app/apikey) • [Mistral Keys](https://console.mistral.ai/api-keys/) • [Gmail App Passwords](https://myaccount.google.com/apppasswords) • [`docs/configuration.md`](docs/configuration.md#quick-direct-links--generate--copy-api-keys) |
| **Inspect or call the streaming WebSocket endpoint** | [`docs/api.md`](docs/api.md#4-websocket-assistant-controller) |
| **Inspect all 45 built-in agent tools** | [`docs/tools.md`](docs/tools.md#1-tool-catalog-summary) |
| **Learn about Galaxy's custom dedicated browser** | [`docs/browser.md`](docs/browser.md) & [`docs/tools.md`](docs/tools.md#browser-tools-galaxy-custom--system) |
| **Learn about Galaxy's 4 MapLibre GL JS map tools** | [`docs/map_tools.md`](docs/map_tools.md) & [`docs/tools.md`](docs/tools.md#map--geospatial-tools-maplibre-gl-js) |
| **Understand the interactive shell permission prompt** | [`docs/tools.md`](docs/tools.md#3-permission-manager--interactive-guard) |
| **Learn all 14 terminal slash commands (`/help`, `/change-model`, etc.)** | [`docs/cli.md`](docs/cli.md#3-built-in-slash-commands-14-commands) |
| **Use system hotkeys (`Ctrl+Alt+Q`, `Cmd+Shift+L`, etc.)** | [`docs/cli.md`](docs/cli.md#5-global-keyboard-shortcuts) |
| **View or query the SQLite message and chat tables** | [`docs/architecture.md`](docs/architecture.md#4-sqlite-database-schemas) |
| **Switch LLM model or temperature dynamically** | [`docs/agent.md`](docs/agent.md#3-dynamic-model-switching--rate-limit-recovery) & [`docs/api.md`](docs/api.md#6-provider--settings-endpoints-settings) |
| **Fix `Address already in use` or port 8000 conflicts** | [`docs/troubleshooting.md`](docs/troubleshooting.md#4-network--port-conflicts) |
| **Fix missing dependencies on Linux, macOS, or Windows** | [`docs/installation.md`](docs/installation.md#2-platform-specific-dependencies) |

---

## ⚡ Setup & Project Run (One-Command Build)

Galaxy AI features an automated C++ build runner (`tools/builder/build.cpp`). **You do not need to run multiple manual setup commands across separate terminals** (`python -m venv`, `pip install`, `flutter pub get`, etc.). Compiling `build.cpp` sets up the environments, installs all dependencies, packages the backend, and compiles the native desktop app automatically in one step:

### 1. Set Your API Key

```bash
# Copy environment template
cp .galaxy/server/.env.example .galaxy/server/.env
```

Generate and copy your keys directly from the provider dashboards, then paste them into `.galaxy/server/.env`:

| Credential | Direct Link to Generate / Copy | Paste into `.env` |
|---|---|---|
| **Google Gemini** | 🔑 [**Google AI Studio API Keys**](https://aistudio.google.com/app/apikey) ([Cloud Credentials](https://console.cloud.google.com/apis/credentials)) | `GOOGLE_API_KEY` |
| **Mistral AI** *(Optional)* | 🔑 [**Mistral La Plateforme API Keys**](https://console.mistral.ai/api-keys/) | `MISTRAL_API_KEY` |
| **OpenAI** *(Optional)* | 🔑 [**OpenAI API Keys**](https://platform.openai.com/api-keys) | `OPENAI_API_KEY` |
| **Gmail SMTP** *(Optional)* | 🔐 [**Google App Passwords**](https://myaccount.google.com/apppasswords) ([2FA Setup](https://myaccount.google.com/signinoptions/two-step-verification)) | `SMTP_SENDER_PASSWORD` |
| **Ollama Local** *(No Key)* | ⬇️ [**Download Ollama**](https://ollama.com/download) ([`qwen3:8b`](https://ollama.com/library/qwen3:8b)) | Local (`11434`) |

```dotenv
GOOGLE_API_KEY="your-google-ai-studio-api-key"
# MISTRAL_API_KEY="your-mistral-api-key"   # Optional secondary provider
```

> 📖 See [**Configuration Guide (`docs/configuration.md`)**](docs/configuration.md#quick-direct-links--generate--copy-api-keys) for full step-by-step key generation guides, quota dashboards, and Outlook/Yahoo/Zoho SMTP app password links.

### 2. Compile `build.cpp` and Done!

**Linux / macOS:**

```bash
cd tools/builder
g++ -std=c++17 build.cpp -o build && ./build
```

**Windows:**

```cmd
cd tools\builder
g++ -std=c++17 build.cpp -o build.exe && build.exe
```

> **What `build.cpp` does automatically:**
> 1. Detects Python 3.10+, provisions `.galaxy/server/.venv`, upgrades pip, and installs all `requirements.txt` packages (including the pinned Nuitka version).
> 2. Compiles the standalone server & terminal agent binary via Nuitka into `build/server_cli_launcher`.
> 3. Resolves Flutter client dependencies and compiles the native desktop release bundle into `build/`.
> 
> **Done!** Everything is ready to launch.

### 3. Run the Project Binaries

Launch the compiled executables directly from `build/`:

**Linux / macOS:**

```bash
# Run backend server & interactive terminal agent (compiled with Nuitka):
./build/server_cli_launcher

# Or launch the native Flutter desktop app:
./build/galaxy
```

**Windows:**

```cmd
:: Run backend server & interactive terminal agent (compiled with Nuitka):
build\server_cli_launcher.exe

:: Or launch the native Flutter desktop app:
build\galaxy.exe
```

---

## 🏛️ System Architecture Overview

```mermaid
flowchart TD
    subgraph Clients["User Presentation & GUI Layer"]
        Terminal["Interactive Terminal CLI<br/>(prompt_toolkit + Rich)"]
        Flutter["Flutter Desktop Client<br/>(Glowing AI Orb + Multi-Chat)"]
        BrowserWin["Galaxy Custom Browser<br/>(PyQt6 / QtWebEngine)"]
        MapWin["MapLibre GL 3D Map<br/>(Globe / Terrain / Sat)"]
    end

    subgraph Server["FastAPI Backend Runtime (:8000)"]
        Router["FastAPI Router (/agent, /chats, /settings, /ws)"]
        WSHandler["WebSocket Streaming Controller<br/>(/ws/assistant)"]
        CLIParser["Terminal Slash Command Parser (14 Commands)"]

        subgraph AgentEngine["LangChain Agentic Runtime"]
            Agent["ReAct Agent (create_agent)"]
            Provider["LLM Provider (Gemini / Ollama / Mistral / OpenAI)"]
            ModelWatcher["Model Switcher & Quota Watcher"]
            Tools["45 Built-in Native Tools"]
            PermMgr["PermissionManager (Flutter / Terminal Approval)"]
            BrowserContext["Browser Controller (browser.py)"]
            MapContext["MapLibre GL JS Shared Context"]
        end

        subgraph Storage["Dual SQLite Stores"]
            MemDB[("memory.db<br/>(Continuous Session Memory)")]
            ChatDB[("chats.db<br/>(Organized Multi-Session History)")]
        end
    end

    Terminal --> CLIParser
    Terminal --> Agent
    Flutter -->|REST HTTP & WebSocket| Router
    Router --> WSHandler
    WSHandler --> Agent
    CLIParser --> Agent
    Agent --> Provider
    Provider --> ModelWatcher
    Agent --> Tools
    Tools --> PermMgr
    Tools --> BrowserContext
    Tools --> MapContext
    BrowserContext --> BrowserWin
    MapContext --> MapWin
    AgentEngine --> Storage
```

For complete technical specifications on dataflows, sequence diagrams, and process lifecycles, see the [**Architecture Guide**](docs/architecture.md).

---

## 🛠️ Built-in Agent Tools (45 Tools)

All 45 built-in tools are registered in `source/agent/agentTools.py` and exposed to the model. Dynamically discovered MCP tools can also be loaded after approval. Detailed schemas are available in the [**Tools Reference**](docs/tools.md), [**Custom Browser Guide**](docs/browser.md), and [**Map Tools Guide**](docs/map_tools.md):

| Tool Identifier | Category | Purpose | Security Gate |
|---|---|---|:---:|
| `fetch_current_datetime` | System Info | ISO timestamp, localized time & day | Autonomous |
| `fetching_news` | News | Google News search for recent and date-specific news | Autonomous |
| `deep_search` | Research | Multi-source web search and page reading | Autonomous |
| `send_email` | Communication | Outgoing SMTP email dispatch | Approval required |
| `typing_text` | Automation | Keyboard input into the active application | Approval required |
| `inspect_user_system` | Diagnostics | CPU, RAM, platform & OS version report | Autonomous |
| `create_file` | File System | Creates UTF-8 file with directory parents | Autonomous |
| `read_file` | File System | Reads and encodes text files into prompt | Autonomous |
| `delete_file` | File System | Deletes targeted file from filesystem | Approval required |
| `create_folder` | File System | Creates recursive folder paths | Autonomous |
| `delete_folder` | File System | Deletes folder trees | Approval required |
| `build_file_system_tree` | File System | Generates visual directory tree view | Autonomous |
| `archive_compressor` | Archiving | Compresses folders into zip, tar, gztar | Autonomous |
| `archive_extractor` | Archiving | Extracts archives into target directories | Approval required |
| `launch_application` | OS Desktop | Cross-platform desktop application launch | Autonomous |
| `commands_executor` | Shell / Terminal | Executes shell commands in `/bin/bash` or `cmd.exe` | **Flutter / Terminal approval** |
| `open_map` | Geospatial | Opens MapLibre GL JS interactive 3D map | Autonomous |
| `fly_to_location_on_map` | Geospatial | Smooth camera flight to lat/long coordinates | Autonomous |
| `add_marker_on_coordinate_on_map` | Geospatial | Places visual pin markers at coordinate points | Autonomous |
| `calculate_coordinate_distance_on_map` | Geospatial | Calculates great-circle distance (km) between coordinates | Autonomous |
| `open_own_galaxy_custom_browser` | Dedicated Browser | Launches dedicated PyQt6 / QtWebEngine Galaxy Browser | Autonomous |
| `close_own_galaxy_custom_browser` | Dedicated Browser | Closes Galaxy Browser application cleanly | Autonomous |
| `open_default_browser` | System Browser | Opens URL in user's OS-configured default browser | Autonomous |
| `move_file_system_item` | File System | Moves a file or folder, optionally renaming it | Approval required |
| `undo_file_system_move` | File System | Restores a recent move using its single-use undo token | Approval required |
| `create_scheduled_workflow` | Workflows | Schedules a read-only research task | Approval required |
| `list_scheduled_workflows` | Workflows | Lists saved workflow definitions | Autonomous |
| `pause_scheduled_workflow` | Workflows | Pauses a saved definition | Autonomous |
| `resume_scheduled_workflow` | Workflows | Resumes a paused definition | Autonomous |
| `cancel_scheduled_workflow` | Workflows | Cancels a saved definition | Autonomous |
| `list_scheduled_workflow_runs` | Workflows | Reviews recent run status and result | Autonomous |
| `list_tool_action_history` | Audit | Reviews recent redacted tool-call records | Autonomous |
| `list_recent_emails` | Email / IMAP | Lists approved read-only email headers | Approval required |
| `search_calendar_events` | Calendar | Searches read-only Google Calendar events | Approval required |
| `remember_personal_fact` | Personal Memory | Stores an explicitly requested personal memory | User-requested |
| `search_personal_memory` | Personal Memory | Searches the local personal memory store | Autonomous |
| `list_personal_memories` | Personal Memory | Lists saved local personal memories | Autonomous |
| `forget_personal_memory` | Personal Memory | Deletes a selected personal memory | Approval required |
| `list_mcp_servers` | MCP | Lists configured, allowlisted MCP servers | Autonomous |
| `discover_mcp_tools` | MCP | Discovers available tools from an allowlisted MCP server | Approval required |
| `call_mcp_tool` | MCP | Calls an approved tool on an allowlisted MCP server | Approval required |

---

## 📁 Repository Directory Structure

```text
/
├── README.md                    # Master Hub connecting all docs & builds
├── docs/                        # Complete technical documentation suite
│   ├── architecture.md          # System topology, process boundaries & SQLite schemas
│   ├── installation.md          # OS dependencies & setup instructions
│   ├── configuration.md         # Environment variables, browser configs & database paths
│   ├── api.md                   # REST endpoints & WebSocket streaming specs
│   ├── cli.md                   # Launch arguments, 14 slash commands & hotkeys
│   ├── agent.md                 # LangChain ReAct loop, model switching & providers
│   ├── tools.md                 # 45 agent tools & PermissionManager
│   ├── browser.md               # Galaxy Custom Browser (PyQt6 / QtWebEngine)
│   ├── map_tools.md             # MapLibre GL JS 3D map tools & coordinate system
│   ├── build.md                 # Unified C++ build system documentation
│   └── troubleshooting.md       # Diagnostic guide & error resolutions
│
├── .galaxy/
│   ├── client/                  # Flutter Desktop UI (AI Orb, chat sidebar)
│   └── server/                  # FastAPI server, LangChain agent & SQLite databases
│       ├── main.py              # CLI agent entry point
│       ├── server.py            # FastAPI ASGI application definition
│       ├── startGalaxy.py       # Dual background server & CLI launcher
│       ├── requirements.txt     # Python dependency specifications
│       └── source/              # Modular backend source code
│           ├── agent/           # LangChain ReAct engine & tools registry
│           ├── terminal/        # CLI runtime, 14 slash commands & download progress UI
│           ├── config/          # Browser configs, paths & environment
│           ├── memory/          # SQLite database managers (memory.db & chats.db)
│           ├── provider/        # Multi-provider LLM abstraction (Gemini, Ollama, Mistral, OpenAI)
│           ├── routes/          # API route definitions (/agent, /chats, /settings, /server)
│           ├── security/        # PermissionManager interactive guard
│           └── tools/           # 45 native system, image, research, memory, MCP, map & browser tools
│           └── terminal         # CLI runtime, 14 slash commands & terminal/cli desgin 

├── scripts/                     # Platform build scripts
│   ├── server/                  # buildServer.sh / buildServer.bat
│   └── client/                  # buildAgent.sh / buildAgent.bat
│
└── tools/
    └── builder/                 # Unified C++ build orchestrator (build.cpp)
```

---

## 🔄 Two-Way Document Connectivity Guarantee

To guarantee that users and developers never get stranded in subdirectories:

1. **Top-Level Hub (`README.md`)**: Direct links to all 11 documentation guides with anchor tags to specific sections.
2. **Document-Level Headers**: Every file in `docs/` starts with a top breadcrumb back to `[🏠 Root README / Master Index](../README.md)`.
3. **Document-Level Footers**: Every file in `docs/` ends with a complete cross-reference matrix to every other guide in the repository.
4. **Direct Paths**: All relative paths link directly within the repository, ensuring all links work seamlessly across GitHub, markdown viewers, and IDEs.
