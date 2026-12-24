# REST & WebSocket API Reference

> **Galaxy AI Documentation Hub**: [🏠 Root README / Master Index](../README.md) • [📂 Docs Directory](./)

The Galaxy AI Agent server exposes both HTTP REST endpoints and a real-time streaming WebSocket connection on port `8000` (or the port defined by `AGENT_SERVER_RUNNING_PORT`).

All HTTP routes, including `/health`, and `/ws/assistant` require `Authorization: Bearer <local-token>`. The desktop client reads or creates the per-user token at `~/.galaxy/local-api-token`; the backend uses the same file. Filesystem tools block direct access to this token path. Keep it private and do not put its contents in logs, screenshots, or support reports. API scripts should read the token from that file and send the header. The server remains bound to loopback; do not expose it through a public reverse proxy.

Requests are limited per authenticated local client using a 60-second sliding window: up to 120 ordinary HTTP requests, 12 agent turns shared across REST and WebSocket, 12 provider discovery/model-pull operations, and 120 WebSocket messages. Unauthenticated HTTP requests are capped at 20 per minute per local source. HTTP throttling returns `429` with `Retry-After`; a WebSocket that exceeds its message limit is closed with code `1013`, and excess turns receive a structured `RATE_LIMITED` event. Limits reset when the server process restarts.

---

## 1. Base URL & Network Routing

- **HTTP REST Base**: `http://127.0.0.1:8000`
- **WebSocket Base**: `ws://127.0.0.1:8000`

All route namespaces are aggregated in `source/routers/allRoutes.py` and served by the FastAPI application instance (`source/server.py`).

---

## 2. Health & Status

### `GET /health`
Verifies that the FastAPI server daemon and agent runtime are active and healthy.

- **Request Headers**: `Authorization: Bearer <local-token>`
- **Response**: `200 OK`
```json
{
  "Status": 200,
  "Message": "AI Agent Server Health Is Good."
}
```

---

## 3. Desktop dashboard endpoints

These loopback-only routes provide the Flutter dashboard with system usage, backend-discovered tool metadata, bounded recent logs, weather and speech preferences, and an allowlisted environment-variable editor. Status reads return variable names and configured booleans. A separate explicit reveal action can return one requested allowlisted value to the local desktop UI; update and remove actions also require explicit user actions. Editable environment settings cover AI providers, email, calendar, weather/travel, voice/TTS, and MCP. Log results are limited to the latest 200 lines and redact common credential patterns. Restart the backend after edits when integrations that read settings at startup need to reload them.

- `GET /system/usage`: per-core and total CPU load, processor name/core counts/frequency, RAM totals and use, the system volume's capacity/use, OS/version/architecture/hostname/uptime/process count, GPU telemetry when supported, Galaxy process RAM/thread count, and network totals/rates/interfaces/IP addresses. It does not enumerate other mounted drives.
- `GET /system/tools`: current native and discovered MCP tool names, descriptions, categories, input schemas, response schemas, and response mode, sourced from the running backend registry. Primitive return annotations are included (for example `type: string`) even when LangChain only supplies a generated schema title. A string-returning tool may serialize different JSON/text content for success and error outcomes; that dynamic content is not presented as a fixed object schema.
- `GET /system/connections`: configured MCP server transport and loaded tool counts plus phone-pairing capability status. It never returns MCP command arguments or credential values.
- `POST /system/mcp/discover`: body `{"server_name":"local_server"}`; explicitly connects to an already allowlisted MCP server, discovers schemas, and loads tools into the agent for the next turn. Calls still require approval when the agent invokes them.
- `POST /system/speech/transcribe?language=<mode>`: accepts a short mono 16-bit PCM WAV body at the configured sample rate and returns local Faster-Whisper transcription metadata. The optional selected mode is validated against backend-provided supported languages. `auto` and `hinglish` enable automatic language detection; explicit language codes guide Whisper to that language. This route is loopback-only, bounded by the speech recording size/duration limits, and does not send audio to a hosted transcription service. Model setup is described in the [Desktop UI guide](desktop-ui.md#voice).
- `GET /system/speech/preferences`: returns the selected recognition mode and language options supported by the installed Faster-Whisper package. Options are backend-generated; `Auto` is listed first and `Hinglish` is the default.
- `PUT /system/speech/preferences`: body `{"language":"hinglish"}` (or `auto`, `en`, `hi`, or a supported Whisper language code). Saves the desktop's selection locally under the backend databases directory; loopback-only.
- `POST /system/speech/speak`: body `{"text":"…"}`; plays the response through the selected independent TTS provider, then follows the configured fallback chain. The route is loopback-only and returns the provider used and whether it was a fallback.
- `POST /system/speech/stop`: asks the local TTS process to stop its current playback; loopback-only.
- `GET /system/speech/activity`: returns the current local TTS playback flag, normalized PCM level, and a compact 32-band spectrum for the voice visualizer. It is loopback-only; it returns no audio or speech text.
- `GET /system/tts`: returns backend-discovered provider readiness, active provider, fallback order, current UTC-month character usage and configured caps. ElevenLabs includes `voices_verified` and `models_verified` flags to distinguish live API validation from fallback model options. Credentials are never returned.
- `PUT /system/tts`: saves provider, tier, voice/model choices, fallback ordering, per-month character/spend caps, and maximum spoken reply length. Example: `{"provider":"kokoro","tier":"free","fallbacks":["kokoro","ollama_phonon"]}`.
- `PUT /system/tts/credential`: accepts the encrypted `ELEVENLABS_API_KEY` envelope used by `/system/environment`; updates the running process and returns configured status only.
- `GET /system/logs?source=agent|server&limit=100`: latest bounded agent/server log lines.
- `GET /system/environment`: configuration groups and configured/not-configured status.
- `PUT /system/environment`: body contains `name`, base64 `nonce`, and base64 `ciphertext`; the client encrypts the credential JSON with AES-GCM using the local API token before sending. The backend stores the value in encrypted `databases/credentials.db` and returns no value.
- `POST /system/environment/reveal`: body `{"name":"TOMTOM_TRAFFIC_API_KEY"}`; returns an AES-GCM encrypted response envelope. The desktop decrypts it only after the user selects the reveal control.
- `POST /system/environment/remove`: body `{"name":"TOMTOM_TRAFFIC_API_KEY"}`; removes the encrypted database entry and leaves any legacy `.env` line untouched.
- `POST /system/environment/migrate`: body `{"confirmed":true}`; copies allowlisted legacy `.env` values into encrypted storage without changing the original file.
- `GET /system/weather/location`: loads the saved weather-location preference from the backend database directory.
- `PUT /system/weather/location`: saves the selected city or device coordinates under the active runtime root at `databases/weather-location.json`; the Flutter client does not own the persistent JSON file.
- `GET /system/weather?location=Delhi`: accepts a city/place or a `latitude,longitude` pair from device location. Returns resolved location; current temperature, humidity, apparent temperature, weather code, wind, precipitation, pressure, visibility, and UV; hourly forecast arrays for temperature, apparent temperature, humidity, rain probability, weather code, wind and UV; up to three daily forecast rows with high/low, precipitation probability, sunrise and sunset; and current air-quality index/pollutants. Weather variables/endpoints are configured in `source/config/toolConfigurations/weatherTravelConfig.py` and fetched by the existing Open-Meteo integration.

The weather-location preference is stored by the backend at `databases/weather-location.json` under the active runtime root; the desktop sends the selected city/coordinates to the routes above. The environment editor is for desktop-local configuration. Do not expose these routes through a public reverse proxy.

## 4. Agent Execution Endpoints

### `POST /agent/generate`
Synchronous single-turn agent execution. Takes a user prompt, processes historical memory, executes relevant tools, and returns the response.

- **Path**: `/agent/generate`
- **Method**: `POST`
- **Request Headers**: `Content-Type: application/json`
- **Request Body**:
```json
{
  "prompt": "What is the current time and system CPU status?"
}
```
- **Response**: `201 Created`
```json
{
  "status": 201,
  "response": "The current time is 2026-12-03 04:30:00 and CPU utilization is at 18%.",
  "images": []
}
```
- **Error Response**: `400 Bad Request` (when prompt is empty)
```json
{
  "Status": 400,
  "Error": "Prompt Is Empty"
}
```

---

### `GET /generated-images/{image_id}`
Returns a PNG from the server's configured `databases/generated_images` folder. Generated opaque IDs continue to work; manually added PNGs are also listed by `GET /generated-images` and can be served when the basename contains only letters, digits, dots, underscores, or hyphens and starts with a letter or digit (for example, `image.png`). Other path-like names are rejected.

The image-generation tool call is lazy: Gemini's image client is initialized only when that tool is first used. Set `GALAXY_GEMINI_IMAGE_MODEL` to select the configured Gemini image model. An optional local Qwen Image API can be configured with `GALAXY_QWEN_IMAGE_API_URL` and `GALAXY_QWEN_IMAGE_MODEL`.

---

## 5. WebSocket Assistant Controller

### `WebSocket /ws/assistant`
Real-time streaming bidirectional connection. Powers the Flutter desktop client and streaming frontend integrations.

- **Path**: `/ws/assistant`
- **Protocol**: `ws://` or `wss://`

#### Incoming Client Frame (Send Prompt)
```json
{
  "content": "Open Galaxy Browser and search for recent quantum computing papers",
  "chat_id": 2
}
```

#### Protected Tool Approval
When an operation needs user approval, the server sends:

```json
{
  "type": "permission_request",
  "payload": {
    "request_id": "request-id",
    "tool_name": "commands_executor",
    "title": "Galaxy AI wants to run commands",
    "details": "[\"echo hello\"]"
  }
}
```

Flutter displays the details and responds over the same socket:

```json
{
  "type": "permission_response",
  "payload": { "request_id": "request-id", "approved": true }
}
```

Set `approved` to `false` to deny. Missing, late, or disconnected responses are denied by default.

#### Outgoing Server Event Pipeline
The server streams incremental token chunks and lifecycle state changes:

Generated image events use this frame; Flutter resolves the ID through `GET /generated-images/{image_id}`:

```json
{
  "type": "image_result",
  "payload": { "image_id": "0123456789abcdef0123456789abcdef" }
}
```

1. **State Change: Thinking**:
```json
{
  "type": "state_change",
  "payload": {
    "state": "thinking"
  }
}
```

2. **Token Delta Stream (Multiple Chunks)**:
```json
{
  "type": "text_delta",
  "payload": {
    "content": "Opening the custom Galaxy Browser..."
  }
}
```

3. **State Change: Completed**:
```json
{
  "type": "state_change",
  "payload": {
    "state": "completed"
  }
}
```

4. **Done Marker**:
```json
{
  "type": "done",
  "payload": {}
}
```

5. **Error & Rate-Limit Event**:
The server sends an `error` event with a user-facing message and optional code. For a model-limit error:
```json
{
  "type": "error",
  "payload": {
    "code": "MODEL_LIMIT_REACHED",
    "message": "Model limit reached. Please switch to another model."
  }
}
```
If the active Ollama endpoint refuses the connection, the code is `PROVIDER_CONNECTION_ERROR` and the message tells the user to start Ollama/check its configured address or switch providers. The prompt may already have been saved in the selected chat before a model-connection error occurs.

---

## 6. Chat Session Management (`/chats/*`)

Multi-session conversation store backed by SQLite relational database (`chats.db`).

### `POST /chats/create`
Creates a new named chat conversation thread.

- **Request Body**:
```json
{
  "title": "Machine Learning Research"
}
```
- **Response**: `201 Created`
```json
{
  "Status": 201,
  "Message": "Chat Created Successfully",
  "chat_id": 2
}
```

### `GET /chats/load-all`
Fetches a list of all saved chat conversations with IDs and timestamps.

- **Response**: `200 OK`
```json
{
  "Status": 200,
  "chats": [
    {
      "id": 1,
      "title": "Default Chat",
      "created_at": "2026-12-03 04:00:00",
      "updated_at": "2026-12-03 04:30:00"
    },
    {
      "id": 2,
      "title": "Machine Learning Research",
      "created_at": "2026-12-03 04:35:00",
      "updated_at": "2026-12-03 04:45:00"
    }
  ]
}
```

### `POST /chats/load-chat`
Loads all historical messages for a specific chat ID.

- **Request Body**:
```json
{
  "chat_id": 2
}
```
- **Response**: `200 OK`
```json
{
  "Status": 200,
  "messages": [
    {
      "id": 1,
      "chat_id": 2,
      "role": "user",
      "content": "Can you summarize our recent codebase changes?",
      "created_at": "2026-12-03 04:35:10"
    },
    {
      "id": 2,
      "chat_id": 2,
      "role": "assistant",
      "content": "All 71 agent tools and the custom Galaxy Browser are active.",
      "created_at": "2026-12-03 04:35:15"
    }
  ]
}
```

### `POST /chats/save-message`
Manually persists a message into a designated chat session.

- **Request Body**:
```json
{
  "chat_id": 2,
  "role": "user",
  "content": "Calculate the distance between Tokyo and Paris"
}
```

### `PATCH /chats/update-title`
Updates the title of an existing chat session.

- **Request Body**:
```json
{
  "chat_id": 2,
  "new_title": "Geospatial Distance Calculations"
}
```

### `POST /chats/delete`
Permanently deletes a chat session and all associated messages via cascading foreign keys.

- **Request Body**:
```json
{
  "chat_id": 2
}
```

---

## 7. Provider & Settings Endpoints (`/settings/*`)

Endpoints for inspecting and hot-swapping LLM providers and models at runtime.

### `GET /settings/avaliable-providers`
Returns the provider names registered by the running backend. Credentials and account model availability are reported separately by readiness and discovery endpoints.

- **Response**: `200 OK`
```json
{
  "Avaliable Providers": ["Gemini", "Ollama", "Mistral", "OpenAI", "Groq", "DeepSeek"]
}
```

### `GET /settings/avaliable-models`
Lists available model names across all providers.

- **Response**: `200 OK`
```json
{
  "Avaliable Models": [
    "gemini-3.5-flash",
    "gemini-3.6-flash",
    "gemini-3.8-flash",
    "mistral-small-latest",
    "qwen3:8b"
  ],
  "Models By Provider": {
    "Gemini": ["gemini-3.5-flash", "gemini-3.6-flash", "gemini-3.8-flash"],
    "Mistral": ["mistral-small-latest"],
    "Ollama": ["qwen3:8b"],
    "OpenAI": ["gpt-6-luna"],
    "Groq": [],
    "DeepSeek": []
  }
}
```

### `GET /settings/provider-readiness`
Returns configuration/package readiness for Gemini, Mistral, OpenAI, Groq, DeepSeek, and Ollama. It never returns credential values and does not send probe requests to hosted providers. It checks the configured Ollama server's `/api/tags` endpoint (bounded by a two-second timeout) and reports locally installed models.

- **Response**: `200 OK`; includes `configured`, `package_installed` or `reachable`, model lists, and a note clarifying that hosted API health was not checked.
- Set `OLLAMA_BASE_URL` if Ollama is not listening at the default `http://localhost:11434`.

### `GET /settings/discover-models`
Queries each configured provider's read-only model-list endpoint and returns account-visible IDs; it does not update the active model or selectable-model configuration. Requires the corresponding provider API key, except for local Ollama. Provider requests have an 8-second timeout and 1 MB response limit. The response also includes a separately sourced public metadata catalog from [Models.dev](https://models.dev/providers/inference/) for Gemini, OpenAI, Mistral, Groq, DeepSeek, and Ollama when listed. That catalog includes public model IDs, free/paid pricing classification, context/output token caps, and provider status when listed. Public catalog entries are informational and are not made selectable; only configured or account-visible IDs pass provider-switch validation. It does not provide consistent account-specific remaining quota/rate-limit state. Catalog loading is bounded and can return empty if the source is unavailable. Model visibility does not guarantee tool-call compatibility.

### `POST /settings/ollama/models/pull`
Starts a user-requested model pull from the configured local Ollama host. The request model ID is validated; the response uses HTTP `202 Accepted` and includes a job ID. Progress is streamed by Ollama and summarized by the backend.

### `GET /settings/ollama/models/pull/{job_id}`
Polls a pull job for its state, status text, and progress percentage when Ollama reports byte totals. Jobs are held in memory and are lost if the backend restarts; an unknown job ID returns `404`.

See [LLM Provider Management](llm-provider-management.md#local-ollama-model-downloads) for the desktop workflow and [Configuration](configuration.md#llm-provider-credentials-reference) for provider credentials.

### `PATCH /settings/change-agent-provider`
Dynamically changes the active LLM provider and optional target model.

- **Request Body**:
```json
{
  "provider": "Ollama",
  "model": "qwen3:8b"
}
```
- **Response**: `200 OK`
```json
{
  "Success": true,
  "Old Provider": "Gemini",
  "Old Provider Class": "ChatGoogleGenerativeAI",
  "Old Model": "gemini-3.6-flash",
  "New Provider": "Ollama",
  "New Model": "qwen3:8b"
}
```

### `PATCH /settings/change-agent-model`
Hot-swaps the active model for a provider.

- **Request Body**:
```json
{
  "provider": "Gemini",
  "model": "gemini-3.8-flash"
}
```
- **Response**: `200 OK`
```json
{
  "Success": true,
  "Old Provider": "Gemini",
  "Old Provider Class": "ChatGoogleGenerativeAI",
  "Old Model": "gemini-3.6-flash",
  "New Provider": "Gemini",
  "New Model": "gemini-3.8-flash"
}
```

### `PATCH /settings/change-agent-temperature`
Adjusts the sampling temperature for models that support it. Models listed in `GALAXY_OPENAI_MODELS_WITHOUT_TEMPERATURE` reject the update with `422 Unprocessable Entity`; the setting is not applied.

- **Request Body**:
```json
{
  "temperature": 0.3
}
```
- **Response**: `200 OK`
```json
{
  "Success": true,
  "Message": "Successfully Updated The LLM Provider Temperature"
}
```

---

## 8. Server Lifecycle Termination (`/server/*`)

### `POST /server/desktop/disconnect`
Schedules termination of the FastAPI process serving this request after its response is sent. It only targets the current Galaxy server process and does not kill unrelated Python processes.

- **Path**: `/server/desktop/disconnect`
- **Method**: `POST`
- **Response**: `202 Accepted`
```json
{
  "success": true,
  "pid": 12345,
  "message": "Server shutdown requested."
}
```

`GET /server/desktop/disconnect` and the legacy `GET /server/disconnect` remain available for existing CLI integrations. The desktop starts the local server process itself in detached/background mode, then reconnects after the health endpoint becomes available.

---

## 🔗 Cross-Document Reference
- [Desktop UI Guide](desktop-ui.md) — Weather location, tool catalog, and provider screens
- [LLM Provider Management](llm-provider-management.md) — Dynamic model discovery and Ollama downloads
- [Configuration Guide](configuration.md) — API keys, saved paths, and speech setup
- [Architecture Guide](architecture.md) — FastAPI ASGI and Uvicorn process structure
- [Configuration Guide](configuration.md) — Configuring server port and base URL
- [Tools Reference](tools.md) — Catalog of tools invoked through `/agent/generate` and `/ws/assistant`
- [Custom Browser Guide](browser.md) — Browser automation via agent tools
