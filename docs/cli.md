# CLI & Keyboard Controls

> **Galaxy AI Documentation Hub**: [🏠 Root README / Master Index](../README.md) • [📂 Docs Directory](./)

Galaxy AI Agent includes a terminal-based interactive agent runtime powered by `prompt_toolkit` and `rich`, command-line launch arguments, prompt slash-commands, autocompletion, and system-wide keyboard shortcuts.

---

## 1. Startup Arguments (`startGalaxy.py` / `Galaxy Runtime`)

The packaged supervisor is named `Galaxy Runtime`; its server and terminal child processes are named `Galaxy Server` and `Galaxy CLI`. The packaged command is `build/server/"Galaxy Runtime"` (or `"build\\server\\Galaxy Runtime.exe"` on Windows). The source command is `python startGalaxy.py` from `.galaxy/server`.

If the runtime was built with the C++ builder's `--output` option, replace `build/server/` in the packaged command examples below with the chosen destination folder.

```bash
# Linux/macOS launcher:
./build/server/"Galaxy Runtime" [OPTIONS]

# Windows launcher:
"build\server\Galaxy Runtime.exe" [OPTIONS]

# Or directly from the backend folder:
python startGalaxy.py [OPTIONS]
```

### Options Matrix

| Command | Effect |
|---|---|
| `build/server/Galaxy Runtime[.exe]` (or `python startGalaxy.py`) | Starts **both** the FastAPI server (background) and the interactive terminal agent. |
| `build/server/Galaxy Runtime[.exe] server=true` | Starts only the background FastAPI server. |
| `build/server/Galaxy Runtime[.exe] agent=true` | Starts only the interactive terminal agent. |
| `build/server/Galaxy Runtime[.exe] server=true agent=false` | Starts only the server; omits the agent terminal. |
| `build/server/Galaxy Runtime[.exe] server=false agent=true` | Starts only the agent; omits starting the server. |
| `build/server/Galaxy Runtime[.exe] -h` or `--help` | Prints the launcher help menu and exits immediately. |

At startup, the launcher checks the local MapLibre JavaScript and stylesheet files. Missing or incomplete files are downloaded with a live CLI progress display; startup continues if the network download fails, and the map reports that its assets are unavailable.

---

## 2. Interactive Terminal Agent Interface

When launched with `agent=true` (or directly via `python main.py`):

1. The terminal displays the animated Galaxy AI startup banner.
2. A background keyboard mapping thread initializes to register global hotkeys.
3. The prompt displays a dynamic status header:
   ```text
   ╭─ Galaxy • Gemini:gemini-3.8-flash • /help • /change-model
   ╰─ User : 
   ```
4. **Command Autocompletion**: Integrated via `prompt_toolkit.completion.WordCompleter`. Pressing `Tab` autocompletes all registered slash commands and keywords.
5. **Real-time Reasoning & Streaming**: As the agent reasons and executes tools, the Rich UI renders:
   - Thinking status spinner
   - Active tool execution badge (e.g. `Executing: open_own_galaxy_custom_browser`, `Executing: open_map`)
   - Streaming response tokens in real-time
6. **Graceful Exit**: Typing `/exit` or `quit-agent` shuts down the CLI. Pressing `Ctrl+C` during an active response stops that turn and returns to the prompt; at the idle prompt it clears the current input.

---

## 3. Built-in Slash Commands (16 Commands)

The agent parses slash commands entered at the `User : ` prompt via `source/terminal/cli/commandRegistry.py`:

| Slash Command | Handler | Description |
|---|---|---|
| `/help` | `commands.help` | Lists the current slash command reference, syntax, categories, and keyboard shortcuts. |
| `/status` | `commands.status` | Displays the current runtime health and operational status. |
| `/tools` | `commands.tools` | Renders an animated live table of all 71 active agent tools. |
| `/version` | `commands.version` | Displays the current release version, maintainer (**Aurion-Dev**), active provider, active model, tool count, Python version, platform, and server endpoint. |
| `/exit` | `commands.exit` | Gracefully closes the interactive agent session. |
| `/clear` | `commands.clear` | Clears the terminal screen buffer. |
| `/providers` | `commands.provider` | Displays configured and account-discovered providers/models, plus the active provider and model. |
| `/env-keys` | `commands.environmentKeys` | Shows configured status for allowlisted settings. Use `--show` to reveal values, `set KEY VALUE` to save into encrypted storage, `remove KEY` to remove from encrypted storage, or `migrate` to copy legacy `.env` values into encrypted storage while preserving `.env`. Aliases: `/env-key`, `/keys`. |
| `/change-model` | `commands.changeModel` | Opens an interactive dialog to select and hot-swap active LLM provider and model. |
| `/model` | `commands.changeModel` | Alias for `/change-model`. |
| `/start-server` | `commands.startServer` | Spawns or restarts the background FastAPI Uvicorn server. |
| `/run-server` | `commands.startServer` | Starts the FastAPI server in the background without opening another terminal; alias for `/start-server`. |
| `/terminate-server` | `commands.terminateServer` | Terminates the running background FastAPI server process. |
| `/cleanup-logs` | `commands.cleanUpLogs` | Rotates and purges old historical agent log files beneath the active runtime's `logs/` directory. |
| `/download-maplibre` | `commands.downloadMapLibre` | Refreshes the local MapLibre JavaScript and stylesheet, showing live download progress. |
| `/maplibre` | `commands.downloadMapLibre` | Alias for `/download-maplibre`. |

### Generated image display

When `generate_image` runs, the CLI shows a cyan framed image card with its dimensions and saved path. With Pillow installed, it also renders a compact true-color thumbnail in the terminal. The CLI then asks whether to open the full image in the operating system's image viewer. If a terminal cannot show color thumbnails, the saved path and viewer option remain available.

---

## 4. Interactive Model Switcher & Quota Fallback

Typing `/change-model` or `/model` launches `modelChangeDialog.py`:
- Shows a terminal loading indicator while configured and account-visible models are gathered. The CLI skips the desktop page's public metadata catalog during this step so selection only waits for usable model choices.
- Merges configured fallback models with account-visible model IDs from the same backend discovery used by the desktop LLM Providers page. Providers without credentials still show their configured fallback models; discovered IDs are added when their account lookup succeeds.
- Lists models under each provider, including installed Ollama models and IDs returned by hosted-provider model endpoints. `/providers` labels each provider's discovery readiness and shows the active provider/model.
- In an interactive terminal, type any part of a provider or model name to filter the list; use **↑/↓** to move and **Enter** to select. Provider and model names are color-coded, with **Active** and session **Limit Reached** states shown inline. Press **Ctrl+C** to cancel.
- In a non-interactive terminal, uses the numbered selection fallback because interactive search and arrow-key controls are unavailable.
- If live discovery fails, the CLI keeps the configured model choices so model switching remains available.
- Automatically intercepts rate-limit and quota errors (`ResourceExhausted`, HTTP 429) during chat turns and prompts the operator to switch models without losing conversation context.

---

Provider/model switching details are also covered in [LLM Provider Management](llm-provider-management.md).

## 5. Global Keyboard Shortcuts

While the CLI is streaming a response, press **Ctrl+C** to stop the current generation and return to the input prompt. The CLI reports that the response was stopped and keeps any partial text already generated in the chat history. This is a terminal-local interrupt; it does not exit the CLI.

Galaxy AI Agent registers system-wide global hotkeys via `source/constants/keyboardShortcuts.py` and `keyboardController.py`. Modifiers automatically adapt based on your platform:
- **macOS (`Darwin`)**: `Cmd`
- **Windows / Linux**: `Ctrl`

| Shortcut | macOS Shortcut | Action | Description |
|---|---|---|---|
| `Ctrl+Shift+L` | `Cmd+Shift+L` | **Clear Screen** | Clears the current active terminal screen. |
| `Ctrl+Alt+Q` | `Cmd+Alt+Q` | **Agent Stop** | Immediately stops the current agent reasoning or streaming loop and exits. |
| `Ctrl+Alt+R` | `Cmd+Alt+R` | **Start Recognition** | Activates voice/audio input recognition mode (`speakMode`). |
| `Ctrl+Alt+Shift+C` | `Cmd+Alt+Shift+C` | **Chat Mode Trigger** | Focuses or initiates interactive terminal chat prompt (`chatMode`). |

> **Note for Linux Users**: The `keyboard` library requires root/superuser privileges or access to `/dev/input` for global key interception outside an active terminal window. Within the terminal window, all standard controls function out of the box.

---

## 🔗 Cross-Document Reference
- [Architecture Guide](architecture.md) — Process model and keyboard thread architecture
- [Installation Guide](installation.md) — Dependencies needed for keyboard handling
- [Tools Reference](tools.md) — Details on the `typing_text` and `commands_executor`
- [API Reference](api.md) — Interacting with the agent without the CLI
