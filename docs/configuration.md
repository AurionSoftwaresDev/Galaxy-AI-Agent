# Configuration & Environment Reference

> **Galaxy AI Documentation Hub**: [🏠 Root README / Master Index](../README.md) • [📂 Docs Directory](./)

This document details all configuration options, environment variables, browser constants, database locations, and logging conventions across Galaxy AI Agent.

---

## 1. Environment Variables (`.env`)

Configuration is managed via Python `dotenv` loaded from `.galaxy/server/.env`. A template is provided at `.galaxy/server/.env.example`.

### Quick Direct Links — Generate & Copy API Keys

Click any direct link below to navigate straight to the provider's dashboard to create, copy, or manage your credentials for `.galaxy/server/.env`:

| `.env` Variable | Direct Key Generator / Copy Page | Secondary Console, Quotas & Docs |
|---|---|---|
| **`GOOGLE_API_KEY`** | 🔑 [**Get / Copy Gemini API Key (Google AI Studio)**](https://aistudio.google.com/app/apikey) | • [Google AI Studio Home](https://aistudio.google.com/)<br/>• [Google Cloud API Credentials](https://console.cloud.google.com/apis/credentials)<br/>• [Google Cloud API Library](https://console.cloud.google.com/apis/library/generativelanguage.googleapis.com)<br/>• [Gemini API Usage & Quotas](https://aistudio.google.com/app/usage) / [Plan Info](https://aistudio.google.com/app/plan_information)<br/>• [Gemini API Key Setup Guide](https://ai.google.dev/gemini-api/docs/api-key) |
| **`MISTRAL_API_KEY`** | 🔑 [**Get / Copy Mistral API Key (La Plateforme)**](https://console.mistral.ai/api-keys/) | • [Mistral AI Console Home](https://console.mistral.ai/)<br/>• [Mistral Billing & Plans](https://console.mistral.ai/billing/)<br/>• [Mistral Usage & Limits](https://console.mistral.ai/usage/)<br/>• [Mistral API Quickstart Docs](https://docs.mistral.ai/getting-started/quickstart/) |
| **Local Ollama** *(No Key Needed)* | ⬇️ [**Download Ollama Runtime**](https://ollama.com/download) | • [Ollama Model Library (`qwen3:8b`)](https://ollama.com/library/qwen3:8b)<br/>• [Ollama Official Models Catalog](https://ollama.com/search)<br/>• [Ollama GitHub & Docs](https://github.com/ollama/ollama/blob/main/README.md) |
| **`SMTP_SENDER_PASSWORD`** *(Gmail)* | 🔐 [**Generate Gmail App Password**](https://myaccount.google.com/apppasswords) | • [Enable Google 2-Step Verification *(Required First)*](https://myaccount.google.com/signinoptions/two-step-verification)<br/>• [Google Account Security Hub](https://myaccount.google.com/security)<br/>• [Gmail SMTP Server Reference](https://support.google.com/mail/answer/7126229) |
| **`SMTP_SENDER_PASSWORD`** *(Other)* | 🔐 [**Outlook / Microsoft App Passwords**](https://account.live.com/proofs/Manage/additional) | • [Yahoo Mail App Passwords & Security](https://login.yahoo.com/myaccount/security/)<br/>• [Zoho Mail App-Specific Passwords](https://accounts.zoho.com/home#security/app_password)<br/>• [iCloud Mail App-Specific Passwords](https://appleid.apple.com/account/manage) |

---

### Step-by-Step: How to Get & Copy Your API Keys

#### 1. Google Gemini (`GOOGLE_API_KEY`)
1. Open [**Google AI Studio — API Keys**](https://aistudio.google.com/app/apikey) (or [**aistudio.google.com/apikey**](https://aistudio.google.com/apikey)) and sign in with your Google account.
2. Click **"Create API key"** (you can create a key in a new or existing Google Cloud project).
3. Click the **Copy** icon next to the generated `AIzaSy...` key.
4. Paste it into `.galaxy/server/.env`:
   ```dotenv
   GOOGLE_API_KEY="AIzaSy..."
   ```
5. *(Optional)* Manage project restrictions or monitor rate limits at [**Google Cloud Credentials**](https://console.cloud.google.com/apis/credentials) or [**AI Studio Usage**](https://aistudio.google.com/app/usage).

#### 2. Mistral AI (`MISTRAL_API_KEY`)
1. Open [**Mistral AI Console — API Keys**](https://console.mistral.ai/api-keys/) and log in.
2. Ensure a free/paid workspace plan is active under [**Mistral Billing**](https://console.mistral.ai/billing/).
3. Click **"Create new key"**, optionally set a name and expiration, and click **Copy**.
4. Paste it into `.galaxy/server/.env`:
   ```dotenv
   MISTRAL_API_KEY="your-mistral-api-key"
   ```

#### 3. Gmail / SMTP App Password (`SMTP_SENDER_PASSWORD`)
> Standard Gmail passwords are rejected by SMTP (`smtp.gmail.com`). You must use a 16-character App Password.
1. Enable 2-Step Verification at [**Google 2-Step Verification**](https://myaccount.google.com/signinoptions/two-step-verification).
2. Open [**Google App Passwords**](https://myaccount.google.com/apppasswords).
3. Enter an app name (e.g., `Galaxy AI Agent`) and click **Create**.
4. Copy the generated 16-character password and paste it into `SMTP_SENDER_PASSWORD` in `.galaxy/server/.env`.

---

### LLM Provider Credentials Reference

| Variable Name | Type | Required | Description | Key Portal |
|---|---|---|---|---|
| `GOOGLE_API_KEY` | String | Conditional* | Google AI Studio API key. Required when using Gemini models (`gemini-3.5-flash`, `gemini-3.6-flash`, `gemini-3.8-flash`). | [AI Studio Keys](https://aistudio.google.com/app/apikey) |
| `MISTRAL_API_KEY` | String | Conditional* | Mistral AI API key. Required when using Mistral models (`mistral-small-latest`). | [Mistral Console Keys](https://console.mistral.ai/api-keys/) |

*At launcher startup, `validateUserEnviromentVariables()` requires at least one of `GOOGLE_API_KEY` or `MISTRAL_API_KEY`. Gemini is selected first when its key is configured; otherwise Mistral is selected. Ollama is available for model switching when its local service is running.*

### Network & Server Configuration

| Variable Name | Type | Default | Description |
|---|---|---|---|
| `AGENT_SERVER_RUNNING_PORT` | Integer | `8000` | The network port on which Uvicorn binds the FastAPI server (`127.0.0.1:<PORT>`). |
| `SERVER_URL` | String | `http://localhost:<PORT>` | The external or base URL used to construct client connection links. |
| `GALAXY_ALLOWED_FILESYSTEM_ROOTS` | Path list | Home, app and project folders | Optional additional folders agent file/archive tools may access. Separate paths with `;` on Windows and `:` on Linux/macOS. |

### SMTP Email Configuration (Optional for `send_email` Tool)

These settings are used by `source/services/sendEmail.py` when the agent invokes the `send_email` tool:

| Variable Name | Type | Example | Description | Setup / App Password Link |
|---|---|---|---|---|
| `SMTP_SENDER_EMAIL` | String | `agentgalaxyai@gmail.com` | Authenticated email address sending the messages. | [Google Account](https://myaccount.google.com/) |
| `SMTP_PORT` | Integer / String | `587` | Port for SMTP server (`587` for TLS or `465` for SSL). | [Gmail SMTP Settings](https://support.google.com/mail/answer/7126229) |
| `SMTP_SERVER_HOST` | String | `smtp.gmail.com` | Hostname of the outgoing SMTP mail server (`smtp.gmail.com`, `smtp.office365.com`, `smtp.mail.yahoo.com`). | [SMTP Reference](https://support.google.com/mail/answer/7126229) |
| `SMTP_SENDER_PASSWORD` | String | `your-app-password` | 16-character App-specific password or authentication credential. | [Gmail App Passwords](https://myaccount.google.com/apppasswords) • [Outlook](https://account.live.com/proofs/Manage/additional) |

### Complete `.env` Template Example

```dotenv
### AI LLM Providers API Keys Configurations ###
# Generate Google Key: https://aistudio.google.com/app/apikey
GOOGLE_API_KEY="AIzaSy..."

# Generate Mistral Key: https://console.mistral.ai/api-keys/
MISTRAL_API_KEY="your-mistral-api-key"

### Network Configurations (Optional) ###
AGENT_SERVER_RUNNING_PORT="8000"
SERVER_URL="http://localhost:8000"

### SMTP Configurations For Sending Emails ###
# Generate Gmail App Password: https://myaccount.google.com/apppasswords
SMTP_SENDER_EMAIL="agentgalaxyai@gmail.com"
SMTP_PORT="587"
SMTP_SENDER_PASSWORD="your-16-char-app-password"
SMTP_SERVER_HOST="smtp.gmail.com"

### Owner Identity ###
OWNER="Made By Aurion"
```

---

## 2. Browser & GUI Configurations

Browser constants are configured in `source/config/browerConfigurations.py`:

```python
APP_NAME    : str  = "Galaxy Browser"
SEARCH_URL  : str  = "https://www.google.com/search?q="
ACCENT      : str  = "#1a73e8"
ICON_PATH   : Path = Path("source/assets/app_icon.png")
```

- **Logging Rules**: `QT_LOGGING_RULES="*.debug=false;js.debug=false;qt.webenginecontext.debug=false"` suppresses verbose Chromium engine terminal logs.
- **Chromium Flags**: `QTWEBENGINE_CHROMIUM_FLAGS="--log-level=3 --disable-logging"` ensures clean console output.

---

## 3. SQLite Database Configuration

All SQLite storage paths are configured in `source/config/databasePaths.py`:

```python
MEMORY_STORE_PATH = Path(...) / "databases" / "memory" / "memory.db"
CHAT_STORE_PATH   = Path(...) / "databases" / "memory" / "chats.db"
```

- **`memory.db`**: Stores continuous conversational turns (`messages` table). Automatically initialized on startup by `initializeAgentMemory()`.
- **`chats.db`**: Stores distinct named chat sessions and associated messages (`chats` and `messages` tables). Automatically initialized by `initializeChatAgentMemory()`.

Both database directories are automatically created if they do not exist.

---

## 4. Log Files & Process Identification

Logs and process state files are managed in `source/config/LogPaths.py`:

- **Directory**: `.galaxy/server/source/logs/`
- **Daily Server Logs**: `Server_YYYY-MM-DD.log` captures all incoming requests, timing (`duration_ms`), and internal traces.
- **PID Lockfile**: `server.pid` stores the active Uvicorn process ID. Used by `findServerPID()`, `/terminate-server`, and `/server/disconnect` to manage graceful process lifecycle.

---

## 5. Flutter Desktop Client Configuration

The Flutter desktop client (`.galaxy/client/lib/api/http_websocket_backend_client.dart`) connects to the local backend using:
- **Default Base URL**: `http://127.0.0.1:8000`
- **Default WebSocket Endpoint**: `ws://127.0.0.1:8000/ws/assistant`
- Both URLs are dynamically configurable via the in-app client settings modal.

---

## 🔗 Cross-Document Reference
- [Installation Guide](installation.md) — Creating the `.env` file during initial setup
- [Architecture Guide](architecture.md) — Schema definitions for `memory.db` and `chats.db`
- [API Reference](api.md) — Endpoints utilizing configured ports and credentials
- [Troubleshooting](troubleshooting.md) — Diagnosing missing environment variables
