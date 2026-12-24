# Desktop UI Guide

> **Galaxy AI Documentation Hub**: [🏠 Root README / Master Index](../README.md) • [📂 Docs Directory](./)

Last updated: 2026-12-22

This guide describes the current Flutter desktop workspace and how to use its main screens. Backend route and payload details are documented separately in the [API guide](api.md).

## Workspace layout

The desktop workspace has a left navigation rail, a central workspace, and an optional Chat panel. The left rail can collapse to icons or expand to show labels; Galaxy’s bundled brand logo remains at the top in both modes, with the “Galaxy AI” wordmark shown when expanded. It contains **Overview**, **Tools**, **Images**, **Weather**, **Environment**, **Activity**, **Voice**, **Voice & TTS**, and **LLM Providers**. Chat and Settings are available from the rail. Style Studio is under **Settings → Appearance**. Chat opens as a separate panel; when the window is too narrow for side-by-side panels, Chat takes over the workspace area.

Starting a new chat opens an unsaved draft and does not create an empty database row. The first message creates the saved conversation; its title comes from the first line of that message and is shortened when needed. Opening the app with no saved chats also stays on a draft until the user sends a message.

At narrower window sizes the navigation rail becomes compact automatically. The Chat panel can be resized by dragging its divider when there is enough room for both panels. The app keeps the existing Galaxy branding and the desktop voice controls.

## Workspace screens

### Overview

Overview summarizes the backend connection, assistant state, and chat message count. It also shows live system usage and quick actions for starting common tasks. Weather now lives in its own sidebar page. System information comes from the local backend; details and supported measurements are in the [API guide](api.md#3-desktop-dashboard-endpoints).

### Tools

Tools is a searchable catalog, not a duplicate quick-action launcher. It shows backend-provided tool names, category badges, descriptions, input schemas, declared return types, and response mode. Search and category filters narrow the list; expanding a tool reveals required/optional input fields and the actual output schema. String-returning tools are identified as text content; when that string contains JSON, its keys can vary by result status, so the catalog does not invent a fixed object schema. The overview and chat retain their own quick actions.

### Weather

Weather has its own sidebar page and location search. The first time it opens, the app asks the operating system for location permission and loads the device location when allowed. It remembers the selected device coordinates or manually searched city through the backend `PUT /system/weather/location` route. The JSON preference is stored at `databases/weather-location.json` under the active runtime root (selected server output folder when packaged, default `build/server/`; `.galaxy/server/` in source mode) (see [API guide](api.md#3-desktop-dashboard-endpoints) and [Configuration guide](configuration.md#3-sqlite-database-configuration)). If permission is denied, city search remains available; the location button lets the user retry. The responsive page presents current conditions in an animated hero, an hourly temperature trend, daily forecast cards, weather details, AQI and pollutant readings, and a sunrise/sunset arc. Values come from the backend's Open-Meteo snapshot. The screen follows the selected Galaxy theme. Device location uses the Flutter Geolocator plugin; the Windows runner supports it with Flutter 3.44 or newer.

### Environment

Environment has a dedicated sidebar page for supported API keys and local integration settings. The page groups settings by service (AI providers, email, calendar, weather/travel, voice/TTS, and MCP); the top count and each group count show how many settings are configured. Floating cards use the selected Galaxy theme's surfaces, accent, and border colors. Newly saved values are encrypted in databases/credentials.db; credential request and reveal payloads are AES-GCM encrypted between the desktop and local backend. A migration card appears when legacy credentials are found in .env.

For each setting, choose **Set** when it is empty or **Replace** when a value is already saved. Enter the new value in the dialog and save it. Use the eye button to explicitly reveal a saved value while checking it; press it again to hide the value. Use the trash button to remove a saved value. The page asks before removal and refreshes the status after a successful change. **Encrypt legacy credentials** asks for confirmation and copies allowlisted .env values into encrypted storage while leaving .env unchanged. Review the migration before manually removing the old file. Keep revealed values private, and hide them when finished. Some integrations read credentials at startup, so restart the backend if the page or integration indicates that a restart is needed.

Settings opens in a centered dialog with a capped content width and clear **Connection**, **Model & language**, and **Voice & shortcuts** groups; Appearance remains a separate expandable section. The backend state is shown as a compact status badge. **Run server** and **Terminate server** have enough horizontal padding and minimum width for their labels, and wrap when space is tight. Temperature and speech language sit side by side when there is room; voice testing and keyboard shortcuts use a second responsive pair. The desktop launches the server in detached mode with no console window, waits for `/health`, then waits for the WebSocket connection result before showing the connected state. Existing branded and previous runtime executable names are recognized. Dashboard CPU and environment panels clear their cached values while disconnected, so offline status does not retain stale system readings. For a standard build, keep the server package in the sibling `server/` directory beside the desktop executable; for a custom package location, set `GALAXY_SERVER_RUNTIME_DIR` to the server package directory before starting the desktop app. Terminate requests stop only the Galaxy server process.

### Activity

Activity shows the backend connection state, active or recent tool activity, the latest error, and recent agent/server logs. Log source can be selected, and **Follow** can be paused while inspecting older lines. Re-enable Follow to return to new log entries.

### Voice

Voice records locally from the microphone. Tap the main microphone button to stop a recording and send it for transcription; the stage shows **Recognizing**, then **Thinking**, then **Speaking** while the agent reply is read aloud. The center core is a vector holographic globe with orbital filaments and a sound-reactive halo. While listening, the UI converts the recorder's measured dBFS level to linear loudness and draws the recent measured amplitude history; microphone automatic gain is disabled so soft and loud speech remain visually distinct. During generated TTS playback, the desktop receives a PCM level and 32-band spectrum from the local backend audio stream. The display is resolution independent and uses no graphics dependency. Tap the main button while recognizing to cancel that turn and record again, while thinking to interrupt the agent, or while speaking to stop playback and return to listening. The **Stop voice** button below the microphone immediately silences playback, cancels active capture, ignores an in-flight transcription, and interrupts agent generation; voice stays paused until you tap the microphone to resume. The separate pause button pauses/resumes microphone capture; stopping a recording discards it only when using Pause or leaving Voice.

Open **Settings → Speech recognition language** to choose **Auto**, **Hinglish** (default), **English**, **Hindi**, or another language supported by the backend's installed Faster-Whisper package. Auto appears first and asks Whisper to detect the language. Hinglish also uses automatic detection; it does not force a language or convert the transcript's script. A selected language is saved locally by the backend and applied to the next voice recording.

Transcription uses the backend's local Faster-Whisper model over a loopback-only route. It does not require an API key or send recorded audio to a hosted speech service. Speech model downloads are disabled by default. If the configured model is not installed locally, follow the setup details for `SPEECH_ALLOW_MODEL_DOWNLOAD` and `SPEECH_ASR_MODEL` in the [Configuration guide](configuration.md#voice-input-and-speech-model). Spoken agent replies use the independent **Voice & TTS** settings; code blocks and links are omitted or simplified in speech.

### Voice & TTS

Open **Voice & TTS** to choose the speech engine used for assistant replies, review provider readiness and monthly usage, select voices/models, and set fallback order. Speech output is separate from the LLM provider used to generate text. The supported choices are Kokoro (local), Ollama Phonon (local), ElevenLabs (cloud, using your key), and the operating-system voice. The system voice remains the final fallback. The **Free** profile keeps ElevenLabs disabled; **Premium** enables the user's own cloud key within local character and estimated-spend caps. These profiles are local usage controls and do not represent a Galaxy subscription check or provider invoice. Use **Save TTS settings** to persist changes. The page can save an ElevenLabs key through the backend without showing it again. Setup prerequisites and exact cap behavior are in [Configuration: Independent text-to-speech providers](configuration.md#independent-text-to-speech-providers).

### Images

**Images** is a dedicated workspace for reviewing generated images and refreshing the saved-image list. Image generation can also be requested through the assistant; the page displays backend-provided PNG records from `databases/generated_images` using the configured backend address. Manually added PNGs appear when their filename uses a safe basename (for example, `image.png`) and the page is refreshed. Image generation needs the relevant provider configuration. See the [Configuration guide](configuration.md#llm-provider-credentials-reference) for provider credentials.

### LLM Providers

This page separates provider selection from general Settings. A global search and filter bar appears immediately above one shared, sorted **All model catalog**; provider cards follow below it. Catalog discovery runs after the configured provider lists load, and the catalog shows a loading state while public/account model metadata is being fetched. Search filters locally on each keystroke and reuses the sorted catalog index. Catalog rows show public pricing/token metadata and can stage a model when that exact ID is account-visible. Public-only entries remain informational. Each provider's account model picker also searches its available IDs, and **Use provider** applies the selected model. Refresh reloads provider model lists. The Ollama section can request and track a local model download. See [LLM Provider Management](llm-provider-management.md) for selection rules and access caveats.

### Appearance

**Style Studio** is inside **Settings → Appearance**. It offers Galaxy, Ice Blue, Solar, Midnight Violet, Emerald Pulse, and Rose Nebula palettes. Custom controls adjust accent, secondary, and background colors with hue sliders, background swatches, or exact 6/8-digit HEX values. Component controls also tune the sidebar background, user chat bubble, and both ends of the voice waveform gradient. The font menu includes common Windows desktop families and applies the selected family through the app theme; unavailable families fall back according to Flutter/platform font resolution. Changes preview live across the workspace through the shared theme palette, including chat and voice visuals.

### Responsive behavior

The navigation rail collapses at narrower widths, and Chat changes from a side panel to the main workspace when both cannot fit. Workspace pages use available viewport constraints; image/weather layouts and Settings pairs adapt their columns, while provider selection and Ollama download controls stack when horizontal space is short. Environment credential names use the remaining row width and their action buttons keep consistent spacing and alignment. The Voice stage scales its padding, orb, and waveform for compact windows. Very long content remains scrollable instead of requiring the window to stay at one fixed size.

## UI implementation references

- Workspace composition: `.galaxy/client/lib/screens/main_screen.dart`
- Sidebar: `.galaxy/client/lib/features/workspace/workspace_sidebar.dart`
- Workspace screens: `.galaxy/client/lib/features/workspace/workspace_page.dart`
- Weather dashboard: `.galaxy/client/lib/features/workspace/weather_page.dart`
- Voice & TTS controls: `.galaxy/client/lib/features/workspace/voice_tts_page.dart`
- Generated image gallery: `.galaxy/client/lib/features/workspace/generated_images_page.dart`
- LLM provider/model controls: `.galaxy/client/lib/features/workspace/llm_providers_page.dart`
- Chat panel and conversation UI: `.galaxy/client/lib/features/chat/presentation/chat_panel.dart`
- Settings dialog and Appearance section: `.galaxy/client/lib/features/settings/presentation/settings_dialog.dart`
- Style Studio controls: `.galaxy/client/lib/features/workspace/style_studio_page.dart`
- LLM provider page: `.galaxy/client/lib/features/workspace/llm_providers_page.dart`
- Theme palette: `.galaxy/client/lib/theme/galaxy_theme.dart`

For speech language and navigation-state details, see [Voice Language & Sidebar Behavior](voice-language-ui.md). For installation, running, and packaging the desktop app, see the [Build & Packaging guide](build.md).
