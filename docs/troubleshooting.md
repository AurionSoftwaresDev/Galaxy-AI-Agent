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

### Symptom: `[Exception] Providers Keys Not Found Check Logs` (Exit code 404)
- **Cause**: Galaxy requires at least one configured LLM provider key at startup. The function `validateUserEnviromentVariables()` checks both `GOOGLE_API_KEY` and `MISTRAL_API_KEY`.
- **Solution**:
  1. Generate or copy a valid key directly from [**Google AI Studio API Keys**](https://aistudio.google.com/app/apikey) or [**Mistral Console API Keys**](https://console.mistral.ai/api-keys/).
  2. Open `.galaxy/server/.env` and ensure at least one API key is defined and not empty:
     ```dotenv
     GOOGLE_API_KEY="AIzaSy..."
     # MISTRAL_API_KEY="your-mistral-api-key"
     ```
  3. Restart the server binary: `./build/server_cli_launcher` (or `python startGalaxy.py`).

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

## 3. Platform & OS Quirks

### Symptom: `AttributeError: module 'ctypes' has no attribute 'windll'` on Linux/macOS
- **Cause**: The module `source/gui/widgets/DialogBox.py` contains a Windows-specific taskbar hook.
- **Occurrence**: Happens only if `validateUserEnviromentVariables()` triggers the GUI error dialog because all API keys are missing on non-Windows systems.
- **Solution**: Configure your `GOOGLE_API_KEY` in `.env` so that the missing-key dialog is never invoked.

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
  - **Alternative**: Change the server port in `.galaxy/server/.env`:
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

---

## 🔗 Cross-Document Reference
- [Configuration Guide](configuration.md) — Environment variables and port configurations
- [Custom Browser Guide](browser.md) — Galaxy Browser architecture & controls
- [Installation Guide](installation.md) — Dependencies and setup commands
- [Architecture Guide](architecture.md) — Process model and logging flow
- [Map Tools Guide](map_tools.md) — Geospatial tool usage
