# Desktop UI Guide

This guide describes the current Flutter desktop workspace and how to use its main screens. Backend route and payload details are documented separately in the [API guide](api.md).

## Workspace layout

The desktop workspace has a left navigation rail, a central workspace, and an optional Chat panel. The left rail can collapse to icons or expand to show labels. It contains **Overview**, **Tools**, **Activity**, **Voice**, **Voice & TTS**, **Style Studio**, **Chat**, and **Settings**. Chat opens as a separate panel; when the window is too narrow for side-by-side panels, Chat takes over the workspace area.

At narrower window sizes the navigation rail becomes compact automatically. The Chat panel can be resized by dragging its divider when there is enough room for both panels. The app keeps the existing Galaxy branding and the desktop voice controls.

## Workspace screens

### Overview

Overview summarizes the backend connection, assistant state, and chat message count. It also shows live system usage and the weather snapshot, plus quick actions for starting common tasks. System information comes from the local backend; details and supported measurements are in the [API guide](api.md#3-desktop-dashboard-endpoints).

### Tools

The Tools screen groups its content into separate collapsible panels so the catalog, connections, and configuration do not form one long page:

- **Backend tool catalog** loads names, descriptions, categories, and input schemas from the running backend. Expand it to browse tools. The search field matches tool name, description, and category. The category dropdown lists every category with its tool count; selecting a category filters the list without changing the window layout.
- Each tool card shows its name, category, source, and description. Expand **Inputs** to read a schema as fields rather than raw JSON. Fields show their type, whether they are required, descriptions, allowed values, defaults/examples, and nested object or array information when provided by the schema.
- **MCP & device connections** shows configured MCP servers, transport, and discovered tool count. Use **Connect** or **Refresh** to discover tools from a server already configured and allowlisted by the backend. Tool calls continue to use the existing approval flow. The phone row reports the backend's current pairing capability; it does not create a phone pairing flow when pairing is unsupported.
- **Environment & API keys** shows which supported settings are configured. Values are masked and are not returned to the UI. Use **Set** or **Replace** to enter an allowed value. Some changes require a backend restart before integrations use them.

The panels use the currently selected Galaxy theme. Tool cards and catalog badges have small hover transitions on desktop. Theme presets and custom colors are managed in **Style Studio** and preview live in the workspace.

### Activity

Activity shows the backend connection state, active or recent tool activity, the latest error, and recent agent/server logs. Log source can be selected, and **Follow** can be paused while inspecting older lines. Re-enable Follow to return to new log entries.

### Voice and Chat

Voice records locally from the microphone. Tap the main microphone button to stop a recording and send it for transcription; the stage shows **Recognizing**, then **Thinking**, then **Speaking** while the agent reply is read aloud. Tap the main button while recognizing to cancel that turn and record again, while thinking to interrupt the agent, or while speaking to stop playback and return to listening. The **Stop voice** button below the microphone immediately silences playback, cancels active capture, ignores an in-flight transcription, and interrupts agent generation; voice stays paused until you tap the microphone to resume. The separate pause button pauses/resumes microphone capture; stopping a recording discards it only when using Pause or leaving Voice.

Open **Settings → Speech recognition language** to choose **Auto**, **Hinglish** (default), **English**, **Hindi**, or another language supported by the backend's installed Faster-Whisper package. Auto appears first and asks Whisper to detect the language. Hinglish uses automatic detection with a prompt favoring Roman Hindi mixed with English. A selected language is saved locally by the backend and applied to the next voice recording.

Transcription uses the backend's local Faster-Whisper model over a loopback-only route. It does not require an API key or send recorded audio to a hosted speech service. Speech model downloads are disabled by default. If the configured model is not installed locally, follow the setup details for `SPEECH_ALLOW_MODEL_DOWNLOAD` and `SPEECH_ASR_MODEL` in the [Configuration guide](configuration.md#voice-input-and-speech-model). Agent responses use the provider selected in **Voice & TTS**; Markdown code blocks and links are omitted or simplified in spoken output. This separate sidebar section lets you inspect provider readiness and monthly use, choose Kokoro, Ollama Phonon, ElevenLabs, or system voice, choose voices/models, set fallback order and monthly limits, and store an ElevenLabs key without showing it back. ElevenLabs is disabled on the app's Free tier; Premium cloud use has app-enforced character and estimated spending caps. If a provider is unavailable or reaches its cap, the backend tries the selected fallbacks and ends with the system voice. Chat remains a separate panel that can be opened from the navigation rail; it supports conversation history and formatted assistant responses, including readable code and tree blocks. Provider setup and cost caveats are in the [Configuration guide](configuration.md#independent-text-to-speech-providers).

### Style Studio

Style Studio offers **Galaxy Default**, **Ice Blue Neon**, **Solar Yellow Neon**, and custom accent/background controls. Changes preview live across the workspace. The current selection is in-memory and resets to Galaxy Default after restarting the client.

## UI implementation references

- Workspace composition: `.galaxy/client/lib/screens/main_screen.dart`
- Sidebar: `.galaxy/client/lib/features/workspace/workspace_sidebar.dart`
- Workspace screens and Tools catalog: `.galaxy/client/lib/features/workspace/workspace_page.dart`
- Theme presets and controls: `.galaxy/client/lib/features/workspace/style_studio_page.dart`
- Theme palette: `.galaxy/client/lib/theme/galaxy_theme.dart`

For installation, running, and packaging the desktop app, see the [Build & Packaging guide](build.md).
