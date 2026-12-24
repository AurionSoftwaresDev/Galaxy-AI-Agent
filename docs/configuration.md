# Configuration & Environment Reference

> **Galaxy AI Documentation Hub**: [🏠 Root README / Master Index](../README.md) • [📂 Docs Directory](./)

This document details all configuration options, environment variables, browser constants, database locations, and logging conventions across Galaxy AI Agent.

The desktop and local backend authenticate each HTTP route and the assistant WebSocket using a shared per-user bearer token stored at `~/.galaxy/local-api-token` (on Windows, under `%USERPROFILE%\.galaxy\local-api-token`). The desktop creates it on first launch; the backend and CLI read the same file. Filesystem tools explicitly deny this token path. Do not share or log its contents. This token protects local loopback access; it is not an account login and does not protect a machine from another process running as the same OS user.

## Backend endpoint constants

Integration URLs used by backend features are collected in `.galaxy/server/source/config/serviceUrls.py` (Google OAuth and Calendar API, DuckDuckGo research search, and browser search/home links). Map library and tile endpoints remain in `.galaxy/server/source/config/Urls.py`. The local Qwen image API URL is configurable through `GALAXY_QWEN_IMAGE_API_URL`; its default is held in `.galaxy/server/source/config/toolConfigurations/imageGenerationConfig.py`.

---

## 1. Environment Variables (`.env`)

Configuration is managed by the desktop **Environment** page or the terminal /env-keys command. New and replaced allowlisted credentials are encrypted in the active runtime's databases/credentials.db; the database uses a separate random key protected with Windows DPAPI (and a per-user private file on macOS/Linux). Desktop credential values use authenticated AES-GCM encryption in both HTTP directions. Existing .env values remain supported; Galaxy never deletes or rewrites .env during credential migration, edits, or removal. The desktop offers **Set**, **Replace**, explicit reveal/hide, remove, and a confirmed action to copy .env values into encrypted storage. After reviewing a successful migration, remove the old file yourself if desired. See the [Desktop UI guide](desktop-ui.md#environment) and the [CLI guide](cli.md#3-built-in-slash-commands-16-commands).

The backend must decrypt credentials in process memory when a provider uses them; authenticated encryption cannot make a value both usable and mathematically unrecoverable. On Windows, DPAPI protects the separate storage key for the current OS user. On macOS/Linux, the key file is restricted to the current user. These measures protect stored files from casual or cross-user access; they do not protect credentials from malware or another process running as the same user.
The terminal command /env-keys (aliases /env-key and /keys) lists allowlisted settings and their configured status. /env-keys --show reveals values in the terminal; use that only when the terminal is private. Use /env-keys set KEY VALUE to encrypt a value, /env-keys remove KEY to remove it from encrypted storage, and /env-keys migrate to copy allowlisted legacy .env values into the encrypted store. Migration preserves .env. Restart Galaxy after changes so integrations reload credentials.

### Quick Direct Links — Generate & Copy API Keys

Click a direct link below to create or manage a provider credential, then enter it in the desktop **Environment** page or with /env-keys set KEY VALUE. Galaxy stores managed values in its encrypted local database; saved values stay hidden unless you explicitly reveal them in the desktop page or use /env-keys --show in the terminal:

| `.env` Variable | Direct Key Generator / Copy Page | Secondary Console, Quotas & Docs |
|---|---|---|
| **`GOOGLE_API_KEY`** | 🔑 [**Get / Copy Gemini API Key (Google AI Studio)**](https://aistudio.google.com/app/apikey) | • [Google AI Studio Home](https://aistudio.google.com/)<br/>• [Google Cloud API Credentials](https://console.cloud.google.com/apis/credentials)<br/>• [Google Cloud API Library](https://console.cloud.google.com/apis/library/generativelanguage.googleapis.com)<br/>• [Gemini API Usage & Quotas](https://aistudio.google.com/app/usage) / [Plan Info](https://aistudio.google.com/app/plan_information)<br/>• [Gemini API Key Setup Guide](https://ai.google.dev/gemini-api/docs/api-key) |
| **`MISTRAL_API_KEY`** | 🔑 [**Get / Copy Mistral API Key (La Plateforme)**](https://console.mistral.ai/api-keys/) | • [Mistral AI Console Home](https://console.mistral.ai/)<br/>• [Mistral Billing & Plans](https://console.mistral.ai/billing/)<br/>• [Mistral Usage & Limits](https://console.mistral.ai/usage/)<br/>• [Mistral API Quickstart Docs](https://docs.mistral.ai/getting-started/quickstart/) |
| **`GROQ_API_KEY`** *(Optional)* | 🔑 [**Groq API Keys**](https://console.groq.com/keys) | • [Groq API docs](https://console.groq.com/docs/openai) |
| **`DEEPSEEK_API_KEY`** *(Optional)* | 🔑 [**DeepSeek API Keys**](https://platform.deepseek.com/api_keys) | • [DeepSeek API docs](https://api-docs.deepseek.com/) |
| **`OPENAI_API_KEY`** | 🔑 [**Create an OpenAI API Key**](https://platform.openai.com/api-keys) | • [OpenAI API Documentation](https://platform.openai.com/docs/overview) |
| **Local Ollama** *(No Key Needed)* | ⬇️ [**Download Ollama Runtime**](https://ollama.com/download) | • [Ollama Model Library (`qwen3:8b`)](https://ollama.com/library/qwen3:8b)<br/>• [Ollama Official Models Catalog](https://ollama.com/search)<br/>• [Ollama GitHub & Docs](https://github.com/ollama/ollama/blob/main/README.md) |
| **`GOOGLE_CALENDAR_*`** *(Optional)* | 🗓️ [**Google Calendar API OAuth Quickstart**](https://developers.google.com/workspace/calendar/api/quickstart/python) | • [Create OAuth credentials](https://console.cloud.google.com/apis/credentials)<br/>• [OAuth offline access / refresh tokens](https://developers.google.com/identity/protocols/oauth2/web-server)<br/>• [OAuth Playground](https://developers.google.com/oauthplayground/) |
| **`TOMTOM_TRAFFIC_API_KEY`** *(Optional)* | 🚦 [**Create a TomTom API key**](https://developer.tomtom.com/how-to-get-tomtom-api-key) | • [TomTom Traffic Flow API](https://docs.tomtom.com/traffic-api/documentation/tomtom-maps/v1/traffic-flow/flow-segment-data) |
| **`IMAP_*`** *(Optional)* | ✉️ [**Gmail IMAP setup**](https://support.google.com/mail/answer/7126229) | • [Google App Passwords](https://support.google.com/accounts/answer/185833)<br/>• [Yahoo IMAP settings](https://help.yahoo.com/kb/imap-settings-sln4075.html)<br/>• [Microsoft mail server settings](https://support.microsoft.com/en-us/outlook/install-mobile/server-settings-you-ll-need-from-your-email-provider) |
| **`SMTP_SENDER_PASSWORD`** *(Gmail)* | 🔐 [**Generate Gmail App Password**](https://myaccount.google.com/apppasswords) | • [Enable Google 2-Step Verification *(Required First)*](https://myaccount.google.com/signinoptions/two-step-verification)<br/>• [Google Account Security Hub](https://myaccount.google.com/security)<br/>• [Gmail SMTP Server Reference](https://support.google.com/mail/answer/7126229) |
| **`SMTP_SENDER_PASSWORD`** *(Other)* | 🔐 [**Outlook / Microsoft App Passwords**](https://account.live.com/proofs/Manage/additional) | • [Yahoo Mail App Passwords & Security](https://login.yahoo.com/myaccount/security/)<br/>• [Zoho Mail App-Specific Passwords](https://accounts.zoho.com/home#security/app_password)<br/>• [iCloud Mail App-Specific Passwords](https://appleid.apple.com/account/manage) |

---

### Step-by-Step: How to Get & Copy Your API Keys

#### 1. Google Gemini (`GOOGLE_API_KEY`)
1. Open [**Google AI Studio — API Keys**](https://aistudio.google.com/app/apikey) (or [**aistudio.google.com/apikey**](https://aistudio.google.com/apikey)) and sign in with your Google account.
2. Click **"Create API key"** (you can create a key in a new or existing Google Cloud project).
3. Click the **Copy** icon next to the generated `AIzaSy...` key.
4. In Galaxy's **Environment** page, choose **Set** beside `GOOGLE_API_KEY` and paste the key there.
5. *(Optional)* Manage project restrictions or monitor rate limits at [**Google Cloud Credentials**](https://console.cloud.google.com/apis/credentials) or [**AI Studio Usage**](https://aistudio.google.com/app/usage).

#### 2. Mistral AI (`MISTRAL_API_KEY`)
1. Open [**Mistral AI Console — API Keys**](https://console.mistral.ai/api-keys/) and log in.
2. Ensure a free/paid workspace plan is active under [**Mistral Billing**](https://console.mistral.ai/billing/).
3. Click **"Create new key"**, optionally set a name and expiration, and click **Copy**.
4. In Galaxy's **Environment** page, choose **Set** beside `MISTRAL_API_KEY` and paste the key there.

#### 3. Gmail / SMTP App Password (`SMTP_SENDER_PASSWORD`)
> Standard Gmail passwords are rejected by SMTP (`smtp.gmail.com`). You must use a 16-character App Password.
1. Enable 2-Step Verification at [**Google 2-Step Verification**](https://myaccount.google.com/signinoptions/two-step-verification).
2. Open [**Google App Passwords**](https://myaccount.google.com/apppasswords).
3. Enter an app name (e.g., `Galaxy AI Agent`) and click **Create**.
4. Copy the generated 16-character password and enter it beside `SMTP_SENDER_PASSWORD` in Galaxy's **Environment** page.

---

### LLM Provider Credentials Reference

| Variable Name | Type | Required | Description | Key Portal |
|---|---|---|---|---|
| `GOOGLE_API_KEY` | String | Conditional* | Google AI Studio API key. Required when using Gemini models (`gemini-3.5-flash`, `gemini-3.6-flash`, `gemini-3.8-flash`). | [AI Studio Keys](https://aistudio.google.com/app/apikey) |
| `MISTRAL_API_KEY` | String | Conditional* | Mistral AI API key. Required when using Mistral models (`mistral-small-latest`). | [Mistral Console Keys](https://console.mistral.ai/api-keys/) |
| `OPENAI_API_KEY` | String | Optional | OpenAI API key. Required when selecting the OpenAI provider. | [OpenAI API Keys](https://platform.openai.com/api-keys) |
| `GROQ_API_KEY` | String | Optional | Groq credential for the OpenAI-compatible provider. | [Groq API Keys](https://console.groq.com/keys) |
| `DEEPSEEK_API_KEY` | String | Optional | DeepSeek credential for the OpenAI-compatible provider. | [DeepSeek API Keys](https://platform.deepseek.com/api_keys) |
| `GALAXY_OPENAI_MODELS` | Comma-separated strings | `gpt-6-luna` | Optional OpenAI model list exposed through the provider switcher. Defaults to `gpt-6-luna`; set only models enabled for your API account. |
| `GALAXY_OPENAI_MODELS_WITHOUT_TEMPERATURE` | Comma-separated strings | `gpt-6-luna` | Models that reject the sampling `temperature` parameter. Galaxy omits it when creating requests for these models; update this list if you use another model with the same limitation. |
| `OLLAMA_BASE_URL` | String | `http://localhost:11434` | Optional Ollama server base URL; used by the provider and `/settings/provider-readiness` diagnostics. |

Filesystem limits live in `source/config/toolConfigurations/fileSystemConfig.py`: tree traversal visits at most 200 entries and 12 directory levels, command-mode output is capped at 64,000 characters, and `read_file` reads at most 1 MiB. Symbolic links in tree output are listed but not traversed. Archive creation limits are in `source/config/toolConfigurations/archiveExtractionConfig.py`: at most 10,000 file members and 2 GiB of source data. Extraction limits: 1 GiB compressed input, 512 MiB unpacked data, 2,000 archive entries; an existing destination is never overwritten.

Use `GET /settings/discover-models` to query account-visible model IDs from configured hosted providers (Gemini, Mistral, OpenAI, Groq, and DeepSeek) and local Ollama. This makes read-only API requests; it does not alter the provider switcher's configured model list. Configure selected OpenAI IDs using `GALAXY_OPENAI_MODELS`.

*The launcher and backend start without provider credentials. Hosted providers report unavailable until their keys are entered through **Environment**; local Ollama is available when its service is running. Select a provider/model from the desktop **LLM Providers** page after configuration.*

### Network & Server Configuration

| Variable Name | Type | Default | Description |
|---|---|---|---|
| `AGENT_SERVER_RUNNING_PORT` | Integer | `8000` | The network port on which Uvicorn binds the FastAPI server (`127.0.0.1:<PORT>`). |
| `SERVER_URL` | String | `http://localhost:<PORT>` | The external or base URL used to construct client connection links. |
| `GALAXY_ALLOWED_FILESYSTEM_ROOTS` | Path list | Home, app and project folders | Optional additional folders agent file/archive tools may access. Separate paths with `;` on Windows and `:` on Linux/macOS. |
| `MCP_HTTP_ALLOWED_HOSTS` | Comma-separated exact hostnames | `mcp.example.com` | Hostnames permitted for remote MCP Streamable HTTP connections. Remote endpoints must use HTTPS. |
| `MCP_REMOTE_AUTHORIZATION` | Secret string | `Bearer <token>` | Example environment variable for an MCP HTTP auth header referenced by the local MCP config. |

### SMTP Email Configuration (Optional for `send_email` Tool)

These settings are used by `source/services/sendEmail.py` when the agent invokes the `send_email` tool:

| Variable Name | Type | Example | Description | Setup / App Password Link |
|---|---|---|---|---|
| `SMTP_SENDER_EMAIL` | String | `agentgalaxyai@gmail.com` | Authenticated email address sending the messages. | [Google Account](https://myaccount.google.com/) |
| `SMTP_PORT` | Integer / String | `587` | Port for SMTP server (`587` for TLS or `465` for SSL). | [Gmail SMTP Settings](https://support.google.com/mail/answer/7126229) |
| `SMTP_SERVER_HOST` | String | `smtp.gmail.com` | Hostname of the outgoing SMTP mail server (`smtp.gmail.com`, `smtp.office365.com`, `smtp.mail.yahoo.com`). | [SMTP Reference](https://support.google.com/mail/answer/7126229) |
| `SMTP_SENDER_PASSWORD` | String | `your-app-password` | 16-character App-specific password or authentication credential. | [Gmail App Passwords](https://myaccount.google.com/apppasswords) • [Outlook](https://account.live.com/proofs/Manage/additional) |

### Read-only IMAP Connector (Optional for `list_recent_emails`)

The connector requires an IMAP-enabled mailbox. It uses TLS and fetches message headers only; each tool request asks for user approval. This connector currently authenticates with a mailbox username and password/app password; it does not implement OAuth IMAP sign-in. Check that your provider allows this type of IMAP login before creating credentials.

| Variable Name | Type | Example | Description / Where to get it |
|---|---|---|---|
| `IMAP_SERVER_HOST` | String | `imap.gmail.com` | Provider's incoming IMAP hostname. [Gmail IMAP setup](https://support.google.com/mail/answer/7126229), [Yahoo IMAP settings](https://help.yahoo.com/kb/imap-settings-sln4075.html), [Microsoft server settings](https://support.microsoft.com/en-us/outlook/install-mobile/server-settings-you-ll-need-from-your-email-provider). |
| `IMAP_SERVER_PORT` | Integer | `993` | TLS IMAP port for the provider; Gmail and Yahoo use 993. See the provider settings above. |
| `IMAP_USERNAME` | String | `user@example.com` | Usually the full mailbox email address; use the account you enabled/configured for IMAP. |
| `IMAP_PASSWORD` | String | App password | Create an app password if your provider requires one: [Google App Passwords](https://support.google.com/accounts/answer/185833), [Microsoft app passwords](https://support.microsoft.com/en-us/accounts-billing/manage/how-to-get-and-use-app-passwords), [Yahoo IMAP/app-password guidance](https://help.yahoo.com/kb/imap-settings-sln4075.html). Keep it in the ignored backend `.env`. |

For Gmail, IMAP is enabled automatically for personal accounts; Google recommends “Sign in with Google” where available, but this connector currently accepts a password/app password. See [Gmail's current IMAP guidance](https://support.google.com/mail/answer/7126229?hl=en).

### Google Calendar and Tasks connectors (Optional)

Google Tasks does **not** need a separate API key. It uses the same Google OAuth Desktop credentials as Calendar: client ID, client secret, and an offline refresh token. The local helper requests `https://www.googleapis.com/auth/calendar.events.readonly` and `https://www.googleapis.com/auth/tasks`; the Tasks scope permits task-list and task mutations, which Galaxy separately approval-gates per tool call. If you previously authorized Calendar only, run the helper again to grant Tasks access. In the same Google Cloud project, enable both the Calendar API and [Google Tasks API](https://console.cloud.google.com/apis/library/tasks.googleapis.com). Follow Google's [Calendar API quickstart](https://developers.google.com/workspace/calendar/api/quickstart/python) to create a Cloud project, configure the consent screen, and create an OAuth client with application type **Desktop app**. Then run this local helper from `.galaxy/server`:

```powershell
python -m source.services.googleCalendarOAuthSetup C:\path\to\client_secret.json
```

It opens Google's consent page for read-only Calendar and Tasks access, receives the callback on a temporary loopback port, and stores the client ID, client secret, and refresh token in the encrypted local database without printing the token. Restart Galaxy afterward. The helper uses Google's [OAuth offline-access flow](https://developers.google.com/identity/protocols/oauth2/web-server); its browser consent and refresh-token setup are local to Galaxy.

| Variable Name | Type | Description / Where to get it |
|---|---|---|
| `GOOGLE_CALENDAR_CLIENT_ID` | String | OAuth client ID created in [Google Cloud Console → APIs & Services → Credentials](https://console.cloud.google.com/apis/credentials). |
| `GOOGLE_CALENDAR_CLIENT_SECRET` | Secret | Secret belonging to that OAuth client; available with the client in [Google Cloud Credentials](https://console.cloud.google.com/apis/credentials). |
| `GOOGLE_CALENDAR_REFRESH_TOKEN` | Secret | Offline-access refresh token granted both read-only Calendar events and Google Tasks scopes by the local helper above. |

If you prefer manual setup, keep all three values in the active runtime `.env`; do not commit or paste them into chat. OAuth verification/testing requirements depend on how the Google consent screen is configured.

### Complete `.env` Template Example

```dotenv
### AI LLM Providers API Keys Configurations ###
# Generate Google Key: https://aistudio.google.com/app/apikey
GOOGLE_API_KEY="AIzaSy..."

# Generate Mistral Key: https://console.mistral.ai/api-keys/
MISTRAL_API_KEY="your-mistral-api-key"
# Optional OpenAI-compatible hosted providers
# Groq key: https://console.groq.com/keys
GROQ_API_KEY=""
# DeepSeek key: https://platform.deepseek.com/api_keys
DEEPSEEK_API_KEY=""

OPENAI_API_KEY="your-openai-api-key"
GALAXY_OPENAI_MODELS="gpt-6-luna"

### Network Configurations (Optional) ###
AGENT_SERVER_RUNNING_PORT="8000"
SERVER_URL="http://localhost:8000"

### SMTP Configurations For Sending Emails ###
# Generate Gmail App Password: https://myaccount.google.com/apppasswords
SMTP_SENDER_EMAIL="agentgalaxyai@gmail.com"
SMTP_PORT="587"
SMTP_SENDER_PASSWORD="your-16-char-app-password"
SMTP_SERVER_HOST="smtp.gmail.com"

### Read-only IMAP Connector (optional) ###
# IMAP_SERVER_HOST="imap.gmail.com"
# IMAP_SERVER_PORT="993"
# IMAP_USERNAME="your-address@example.com"
# IMAP_PASSWORD="your-app-password"

### Google Calendar and Tasks connector (optional; Calendar read-only, task edits approval-gated) ###
# GOOGLE_CALENDAR_CLIENT_ID="your-oauth-client-id"
# GOOGLE_CALENDAR_CLIENT_SECRET="your-oauth-client-secret"
# GOOGLE_CALENDAR_REFRESH_TOKEN="your-readonly-refresh-token"

### Owner Identity ###
OWNER="Made By Aurion"
```

---

## Voice Input and Speech Model

The desktop Voice screen records mono WAV locally and sends it only to this project's loopback backend for transcription with the existing Faster-Whisper integration. It does not require a speech API key. The default model is `small`, and model downloads are disabled unless explicitly enabled.

If the model is not already present in the local speech-model cache, add this to the active runtime `.env` for the one-time model download, then start the backend and submit a voice recording:

```env
SPEECH_ALLOW_MODEL_DOWNLOAD=1
```

The first transcription can take longer while the model is downloaded. After it is available locally, set `SPEECH_ALLOW_MODEL_DOWNLOAD=0` (or remove the variable) to keep future runs offline. `SPEECH_ASR_MODEL` selects the model name or a local model folder; `SPEECH_ASR_DEVICE` accepts `auto`, `cpu`, or `cuda`. The default `small` model is a speed/accuracy compromise. For more reliable Hindi, English, and code-switching, try `medium` first; `large-v3` may improve recognition further but needs more compute and responds more slowly, especially on CPU. The desktop **Settings → Speech recognition language** selector defaults to **Hinglish**. **Auto** is the first choice and lets the model detect the spoken language; **English** and **Hindi** guide recognition to those languages. Other languages supported by the installed Faster-Whisper package are loaded from the backend. Auto and Hinglish use automatic language detection. The selected mode is stored locally by the backend and sent with each transcription; it does not change or download the speech model. The human-readable Whisper language catalog, primary Auto/Hinglish/English/Hindi choices, and default mode are maintained in `source/config/speechLanguageConfig.py`; `source/speech/asr/speechLanguages.py` handles dynamic model-supported options and preference persistence. Whisper still selects a dominant language for each recording in Auto/Hinglish modes, so very short recordings containing only a few words from each language can remain less accurate. Speak close to the microphone, reduce background noise, and record a complete phrase rather than stopping mid-sentence. No speech API key is required.

## Independent text-to-speech providers

Agent speech output is selected independently from OpenAI, Gemini, Ollama, and other LLM providers. Manage it in the desktop sidebar under **Voice & TTS**. Provider readiness, voices/models, monthly use, limits, active provider, and fallback order are retrieved from the backend; preferences and usage are kept locally in the ignored active runtime `databases/tts_preferences.json` and `tts_usage.json` files. Speech recognition language preferences use `speech_preferences.json`, and local recognition models use the `speech_models/` directory under the same databases root. Usage resets on the UTC calendar month.

- **Kokoro-82M** is the default, free, offline provider. Install its optional runtime and download the model/config/voice files once using the [Kokoro project guide](https://github.com/hexgrad/kokoro). Runtime checks only use locally cached assets and do not silently download model files. The current upstream package metadata supports Python `>=3.10,<3.14`, which includes this project's Python 3.13 runtime; `requirements.txt` lists Kokoro as an optional pinned dependency because it adds a sizeable PyTorch/runtime stack. `sounddevice` is already used by the project and handles generated audio playback.
- **Ollama Phonon** is an optional English local fallback. Install Ollama 0.40.9 or later and `phonon`, then set its address/model/voice in **Voice & TTS**. The integration checks the model's speech capability and calls Ollama's local `/v1/audio/speech` endpoint. See the [Ollama speech guide](https://docs.ollama.com/capabilities/speech) and [Phonon model page](https://ollama.com/library/phonon). The Ollama API allows up to 4,096 characters per request; this app additionally limits each spoken reply to the configurable maximum.
- **ElevenLabs** is optional premium cloud speech. Add `ELEVENLABS_API_KEY` in **Voice & TTS** (or the private backend `.env`); obtain it from [ElevenLabs API keys](https://elevenlabs.io/app/settings/api-keys). The UI discovers voices and models from the API. Cloud speech is disabled on the app's Free tier. Premium usage is opt-in and guarded by a monthly character cap and an app-side estimated USD cap; defaults are 10,000 cloud characters and $0.80/month. Rates are estimates based on model family; verify current account-specific rates at [ElevenLabs API pricing](https://elevenlabs.io/pricing/api). These safeguards do not read the provider's account balance or invoice, and the provider's billing cycle may differ from this app's UTC calendar month.

The app defaults to Free and does not call ElevenLabs unless Premium is selected. This Free/Premium selector is a local usage profile, not a Galaxy subscription entitlement check; Premium uses the user's own ElevenLabs key and provider billing applies. After a provider error or exhausted cap, the selected fallback chain tries local providers and always ends with the operating system voice. The default fallback order is Kokoro, Ollama Phonon, then system voice. The free local monthly budget defaults to 100,000 characters; Premium local budget defaults to 1,000,000. These app counters are local to this installation. ElevenLabs usage is reserved atomically before a request; definite connection failures and non-success HTTP responses release the reservation. A read/write timeout with an unknown provider outcome keeps the reservation conservatively, and a successful generation remains counted if local playback later fails. When available, the backend checks the selected ElevenLabs voice and TTS model against the account's API lists before reserving usage. A provider marked unavailable may need an optional package/model, a local service, or an API key; the Voice & TTS screen shows the status and setup links. No LLM provider settings are changed by TTS configuration.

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

## Backend data paths

Persistent backend paths are declared in `.galaxy/server/source/config/databasePaths.py` relative to `BACKEND_PATH`. In packaged mode `BACKEND_PATH` is the executable directory (default: `build/server/`, or the folder selected with `--output`); in source mode it is `.galaxy/server/`. Features should import named path constants rather than build a JSON/database path in controllers, tools, or Flutter. Current non-SQLite speech/weather data includes:

| Data | Backend path constant | Stored path |
|---|---|---|
| Saved weather location | `WEATHER_LOCATION_PATH` | `databases/weather-location.json` |
| Speech recognition language | `SPEECH_LANGUAGE_PREFERENCES_PATH` | `databases/speech_preferences.json` |
| Downloaded local speech models | `SPEECH_MODELS_PATH` | `databases/speech_models/` |
| TTS provider preferences | `TTS_PREFERENCES_PATH` | `databases/tts_preferences.json` |
| Monthly TTS usage | `TTS_USAGE_PATH` | `databases/tts_usage.json` |

Weather API endpoints and request limits are separately grouped in `source/config/toolConfigurations/weatherTravelConfig.py`; the weather controller reads/writes the location through `WEATHER_LOCATION_PATH` and creates the databases directory as needed.

## 3. SQLite Database Configuration

All SQLite storage paths are configured in `source/config/databasePaths.py`:

```python
MEMORY_STORE_PATH = Path(...) / "databases" / "memory.db"
CHAT_STORE_PATH   = Path(...) / "databases" / "chats.db"
PERSONAL_TASKS_PATH = Path(...) / "databases" / "personal_tasks.db"
```

- **`memory.db`**: Stores continuous conversational turns (`messages` table). Automatically initialized on startup by `initializeAgentMemory()`.
- **`chats.db`**: Stores distinct named chat sessions and associated messages (`chats` and `messages` tables). Automatically initialized by `initializeChatAgentMemory()`.
- **`personal_tasks.db`**: Stores the user's local personal task list. Created lazily by personal-task tools; task edits require explicit approval and due dates do not trigger scheduled runs.

The database root is created as needed by storage code. The files are `databases/memory.db` and `databases/chats.db` under the active runtime root (the selected package folder when packaged, default `build/server/`; `.galaxy/server/` in source mode).

---

## 4. Log Files & Process Identification

Logs and process state files are managed in `source/config/LogPaths.py`:

- **Directory**: `logs/` under the active runtime root (selected package folder when packaged, default `build/server/logs/`; `.galaxy/server/logs/` in source mode)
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
- [Installation Guide](installation.md) — Building Galaxy and setting up optional credentials in the desktop app
- [Architecture Guide](architecture.md) — Schema definitions for `memory.db` and `chats.db`
- [API Reference](api.md) — Endpoints utilizing configured ports and credentials
- [Troubleshooting](troubleshooting.md) — Diagnosing unavailable providers and integrations


For the desktop model selector, account model discovery, and local Ollama downloads, see [LLM Provider Management](llm-provider-management.md).
