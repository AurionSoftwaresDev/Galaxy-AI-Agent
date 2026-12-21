# Troubleshooting & Frequently Asked Questions

> **Galaxy AI Documentation Hub**: [🏠 Root README / Master Index](../README.md) • [📂 Docs Directory](./)

This guide addresses common setup errors, runtime exceptions, quota limits, and platform quirks encountered in Galaxy AI Agent.

---

## 1. Environment & API Key Errors

### Voice & TTS shows ElevenLabs as unavailable (HTTP 401/403)
- **HTTP 401**: The backend reached ElevenLabs, but it rejected the saved key. Re-enter an active API key; a value can be saved locally while still being expired, revoked, or copied incorrectly.
- **HTTP 403**: Check the key's endpoint permissions and any IP allowlist restrictions in [ElevenLabs API keys](https://elevenlabs.io/app/settings/api-keys).
- **Model/voice setup**: `eleven_v3` is a valid model ID. After the provider connects, choose an ElevenLabs voice in **Voice & TTS** and save the settings. The speech request needs both a model ID and voice ID.
- A plain request to `https://api.elevenlabs.io` only checks network reachability; authenticated API requests also need the `xi-api-key` header. The key is never returned by Galaxy's API or written to logs.

### Hosted LLM provider reports unavailable
- Galaxy starts without an LLM API key. Open the desktop **Environment** page, choose **Set** beside the provider key, and save it. Status only shows whether a value is configured; use **Replace** to update it. The reveal control intentionally displays an existing value when selected. The CLI can manage the same allowlisted settings with `/env-keys`; see the [CLI guide](cli.md#3-built-in-slash-commands-16-commands).
- Restart the backend after changing a key, then use **LLM Providers** to refresh provider/model availability. Local Ollama does not need a cloud API key.

### Build stops with a LangChain dependency `ResolutionImpossible`
- Use the current `.galaxy/server/requirements.txt` through the unified builder. Its `langchain-core==1.9.5` pin satisfies the `langchain-openai==1.8.10` requirement (`langchain-core>=1.9.4,<2.0.0`); the OpenAI adapter should appear only once in the requirements file.
- If the error still reports `langchain-core==1.6.1`, the build is reading an older requirements file or a different checkout. Confirm the builder is running from this repository and that its server script points to `.galaxy/server/requirements.txt`.

### Build warns that cx_Freeze conflicts with setuptools
- The cx_Freeze 8.6.4 build requirement accepts `setuptools>=78.1.1,<83.0`; this project pins `setuptools==82.0.0` so its runtime `distutils` compatibility shim and the freezer share a compatible version.
- The server build script runs `pip check` after installing both requirement files and stops if they conflict. If a build reports setuptools 84, it is using stale requirements or a different checkout; stop before treating that package as a clean build environment.

### Packaged CLI fails with `ModuleNotFoundError: No module named 'main'`
- The CLI executable imports the backend's top-level `main.py`, which is outside the packaging entry-point folder. The cx_Freeze setup now adds the backend directory to its module search path and explicitly includes `main`.
- Rebuild the server/CLI package with `build.exe --server` and launch the newly published `Galaxy CLI.exe` through `Galaxy Runtime.exe`. An executable built before this packaging fix still contains the missing-module error.

---

## 2. Model Quota & Rate-Limit Exhaustion (HTTP 429 / ResourceExhausted)

### Symptom: `Model limit reached. Please switch to another model.`
- **Cause**: The active LLM (e.g. `gemini-3.6-flash`) has exceeded its free tier requests per minute (RPM) or daily token quota.
- **Check Quotas & Billing Directly**:
  - **Google Gemini**: Inspect rate limits at [**Google AI Studio Usage**](https://aistudio.google.com/app/usage), [**AI Studio Plan Info**](https://aistudio.google.com/app/plan_information), or [**Google Cloud Quotas**](https://console.cloud.google.com/apis/api/generativelanguage.googleapis.com/quotas).
  - **Mistral AI**: Check limits and billing at [**Mistral Usage**](https://console.mistral.ai/usage/) and [**Mistral Billing**](https://console.mistral.ai/billing/).
- **Built-in Recovery**:
  - **In CLI Chat**: The error is automatically caught by `isModelLimitError()`. The interactive model switcher dialog appears automatically on screen. Select **Ollama** (`qwen3:8b`), **Mistral** (`mistral-small-latest`), or an alternate Gemini tier (`gemini-3.8-flash` / `gemini-3.5-flash`) to resume without losing conversational context.
  - **Manual Model Switch**: You can also manually switch models anytime by entering `/change-model` or `/model`.
  - **Via REST API**: Send `PATCH /settings/change-agent-model` with your desired provider and model name.

---

---

## 4. Network & Port Conflicts

### Symptom: `Uvicorn failed to bind to 127.0.0.1:8000: Address already in use`
- **Cause**: A previous server instance or another local service is using port 8000.
- **Resolution**:
  - **Linux / macOS**:
    ```bash
    # Identify and terminate process on port 8000
    lsof -i :8000
    kill -9 <PID>
    ```
  - **Windows**:
    ```cmd
    netstat -ano | findstr :8000
    taskkill /PID <PID> /F
    ```
  - **Alternative**: Change the server port in the active runtime `.env`:
    ```dotenv
    AGENT_SERVER_RUNNING_PORT=8080
    ```
    Then update the base URL in the Flutter client settings modal to `http://127.0.0.1:8080`.

---

## 5. Local Ollama Provider Issues

### Symptom: `Connection refused` when invoking local model
- **Cause**: The Ollama daemon is not running on `http://127.0.0.1:11434`.
- **Resolution**:
  1. Ensure Ollama is installed: `ollama --version`.
  2. Start the daemon: `ollama serve`.
  3. Pull the required model: `ollama pull qwen3:8b`.

---

## 6. Shell Command Execution Denied

### Symptom: `ToolExecutionError: User denied permission to execute shell command`
- **Cause**: The `commands_executor` tool requires explicit approval via `PermissionManager`.
- **Resolution**:
  - In Flutter, review the operation in the approval dialog and choose **Allow** or **Deny**.
  - In the interactive terminal, choose **Allow** or **Deny** in the terminal prompt.
  - If no approval interface is connected or the request times out, the operation is denied.

---

## 7. Galaxy Browser & Map GUI Display Diagnostics

### Symptom: Browser window or 3D Map fails to initialize on Linux
- **Cause**: System lacks a running X11/Wayland display server (e.g. running inside a headless container or SSH session without X11 forwarding) or missing QtWebEngine shared libraries (`libnss3`, `libasound2`, `libegl1`).
- **Resolution**:
  1. Install required GUI runtime dependencies:
     ```bash
     sudo apt install -y libnss3 libasound2t64 libegl1 libgl1-mesa-glx
     ```
  2. Run the agent in a standard desktop session (X11, Wayland, macOS Quartz, or Windows Desktop) to allow WebEngine window rendering.

## 8. Rebuilding the Runtime Bundle

### Symptom: cx_Freeze cannot clean the staging folder or the package cannot publish
- **Cause**: A previous build may have left its staging folder busy, or a running packaged Galaxy server/CLI process may have files open in the selected destination.
- **Resolution**: Close the running server/CLI runtime and retry `build.exe --server` (or repeat the same `--output` destination you used before). The builder stages to a sibling `<destination>-staging` folder and merges the completed package into the destination while preserving `.env` and runtime data.

---

## 🔗 Cross-Document Reference
- [Configuration Guide](configuration.md) — Environment variables and port configurations
- [Custom Browser Guide](browser.md) — Galaxy Browser architecture & controls
- [Installation Guide](installation.md) — Dependencies and setup commands
- [Architecture Guide](architecture.md) — Process model and logging flow
- [Map Tools Guide](map_tools.md) — Geospatial tool usage
