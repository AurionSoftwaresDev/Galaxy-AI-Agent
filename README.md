# Galaxy AI Agent

Galaxy AI Agent is a cross-platform desktop assistant built with a Flutter client and a local FastAPI backend. The backend runs a LangChain agent with multiple LLM providers, native tools, local storage, optional speech providers, and integrations such as MCP.

This README is the short entry point to the project. The detailed guides live in [`docs/`](docs/).

## Documentation

| Guide | What it covers |
|---|---|
| [Architecture](docs/architecture.md) | Processes, agent flow, storage, speech subsystem |
| [Installation](docs/installation.md) | Requirements and initial setup |
| [Configuration](docs/configuration.md) | API keys, environment settings, data paths, speech and TTS |
| [API reference](docs/api.md) | REST routes and WebSocket events |
| [Desktop UI](docs/desktop-ui.md) | Workspace, sidebar, tools, weather, voice and settings |
| [Voice language UI](docs/voice-language-ui.md) | Speech language picker and navigation behavior |
| [LLM provider management](docs/llm-provider-management.md) | Provider/model selection and Ollama downloads |
| [Agent](docs/agent.md) | Agent execution, providers, model switching and memory |
| [Tools](docs/tools.md) | Native tool catalog, schemas and approval controls |
| [CLI](docs/cli.md) | Terminal usage, slash commands and hotkeys |
| [Build and packaging](docs/build.md) | Unified builder and platform release scripts |
| [Installer guide](docs/installer.md) | Windows signed release flow and Linux/macOS support status |
| [Troubleshooting](docs/troubleshooting.md) | Common setup and runtime issues |
| [Browser](docs/browser.md) | Galaxy's desktop browser integration |
| [Map tools](docs/map_tools.md) | Interactive map tools and coordinate operations |

Every guide links back to this README. The guides are the source of detail; this page provides the project overview and navigation.

## Project overview

- **Desktop client:** Flutter workspace for chat, voice, generated images, weather, tools, LLM providers and settings.
- **Backend:** Local FastAPI server connected to the desktop over HTTP and WebSocket.
- **Agent:** LangChain runtime with provider/model selection and **71 native tools**. Dynamically discovered MCP tools can also be made available.
- **Speech:** Local Faster-Whisper recognition and independently configured TTS providers with fallback behavior.
- **Storage:** Local SQLite stores and backend-owned JSON preferences under the active runtime `databases/` directory (beside the packaged executable; default `build/server/databases/`).
- **Additional desktop features:** Galaxy browser, interactive maps, MCP connections and local system dashboard.

See [Tools](docs/tools.md) for the current catalog and [Desktop UI](docs/desktop-ui.md) for the workspace screens.

## Quick start

1. Review [system requirements and setup](docs/installation.md).
2. Start Galaxy without credentials, then use the desktop **Environment** page to add keys for any hosted providers you want. Galaxy stores them locally; no manual `.env` setup is needed. See [Configuration](docs/configuration.md) for key links and optional integrations.
3. Build and launch with the steps for your platform in [Installation](docs/installation.md) and [Build and packaging](docs/build.md).

The project can use local Ollama models. Cloud providers and integrations require their own credentials; they are optional unless you select a feature that needs them.

## System flow

```mermaid
flowchart LR
    Desktop[Flutter desktop] -->|HTTP and WebSocket| Backend[Local FastAPI backend]
    CLI[Terminal CLI] --> Agent[LangChain agent]
    Backend --> Agent
    Agent --> Providers[LLM providers]
    Agent --> Tools[Native and MCP tools]
    Agent --> Storage[Local SQLite and app data]
    Desktop --> Speech[Local speech recognition and TTS]
```

For component boundaries and dataflows, see [Architecture](docs/architecture.md). Route details are in the [API reference](docs/api.md).

## Repository layout

```text
/
├── README.md
├── docs/                       # Project and feature guides
├── .galaxy/
│   ├── client/                 # Flutter desktop client
│   └── server/                 # FastAPI backend and agent runtime
│       ├── source/agent/       # Agent setup and tool registry
│       ├── source/config/      # Application, provider, path and tool settings
│       ├── source/controllers/ # Backend request handlers
│       ├── source/models/      # Request and response models
│       ├── source/routes/      # HTTP and WebSocket routes
│       ├── source/speech/      # ASR, TTS and speech session code
│       ├── source/tools/       # Native tool implementations
│       └── packaging/          # cx_Freeze entry points and build-only requirements
├── scripts/                    # Platform build scripts
└── tools/builder/              # Unified C++ build runner
```

## Project references

- [Configuration and credentials](docs/configuration.md)
- [Backend endpoints](docs/api.md)
- [Tool catalog and permissions](docs/tools.md)
- [Desktop workspace](docs/desktop-ui.md)
- [Provider and model switching](docs/llm-provider-management.md)
- [Build steps](docs/build.md)
