# Desktop UI Guide

> **Galaxy AI Documentation Hub**: [🏠 Root README / Master Index](../README.md) • [📂 Docs Directory](./)

Last updated: 2026-12-22

This guide describes the current Flutter desktop workspace and how to use its main screens. Backend route and payload details are documented separately in the [API guide](api.md).

## Workspace layout

The desktop workspace has a left navigation rail, a central workspace, and an optional Chat panel. The left rail can collapse to icons or expand to show labels; Galaxy’s bundled brand logo remains at the top in both modes, with the “Galaxy AI” wordmark shown when expanded. It contains **Overview**, **Tools**, **Images**, **Weather**, **Environment**, **Activity**, **Voice**, **Voice & TTS**, and **LLM Providers**. Chat and Settings are available from the rail. Style Studio is under **Settings → Appearance**. Chat opens as a separate panel; when the window is too narrow for side-by-side panels, Chat takes over the workspace area.

At narrower window sizes the navigation rail becomes compact automatically. The Chat panel can be resized by dragging its divider when there is enough room for both panels. The app keeps the existing Galaxy branding and the desktop voice controls.

## Workspace screens

### Overview

Overview summarizes the backend connection, assistant state, and chat message count. It also shows live system usage and quick actions for starting common tasks. Weather now lives in its own sidebar page. System information comes from the local backend; details and supported measurements are in the [API guide](api.md#3-desktop-dashboard-endpoints).

### Tools

Tools is a searchable catalog, not a duplicate quick-action launcher. It shows backend-provided tool names, category badges, descriptions, input schemas, and response information. Search and category filters narrow the list; expanding a tool reveals formatted schema and output details. The overview and chat retain their own quick actions.

### Weather

Weather has its own sidebar page and location search. The first time it opens, the app asks the operating system for location permission and loads the device location when allowed. It remembers the selected device coordinates or manually searched city through the backend `PUT /system/weather/location` route. The JSON preference is stored at `databases/weather-location.json` under the active runtime root (selected server output folder when packaged, default `build/server/`; `.galaxy/server/` in source mode) (see [API guide](api.md#3-desktop-dashboard-endpoints) and [Configuration guide](configuration.md#3-sqlite-database-configuration)). If permission is denied, city search remains available; the location button lets the user retry. The responsive page presents current conditions in an animated hero, an hourly temperature trend, daily forecast cards, weather details, AQI and pollutant readings, and a sunrise/sunset arc. Values come from the backend's Open-Meteo snapshot. The screen follows the selected Galaxy theme. Device location uses the Flutter Geolocator plugin; the Windows runner supports it with Flutter 3.44 or newer.

### Environment

Environment has a dedicated sidebar page for supported API keys and local integration settings. The page groups settings by service (AI providers, email, calendar, weather/travel, voice/TTS, and MCP); the top count and each group count show how many settings are configured. Floating cards use the selected Galaxy theme's surfaces, accent, and border colors. The reveal, set/replace, and remove controls use outlined rounded-square buttons with a brief scale and accent glow on hover. A privacy banner explains that values stay in Galaxy's local runtime configuration. Status refresh shows names and configured state without loading secrets into the page.

For each setting, choose **Set** when it is empty or **Replace** when a value is already saved. Enter the new value in the dialog and save it. Use the eye button to explicitly reveal a saved value while checking it; press it again to hide the value. Use the trash button to remove a saved value. The page asks before removal and refreshes the status after a successful change. Keep revealed values private, and hide them when finished. Some integrations read credentials at startup, so restart the backend if the page or integration indicates that a restart is needed.

Settings shows the backend endpoint and **Run server** / **Terminate server** controls. The desktop launches the server in detached mode with no console window, waits for `/health`, then waits for the WebSocket connection result before showing the connected state. Existing branded and previous runtime executable names are recognized. Dashboard CPU and environment panels clear their cached values while disconnected, so offline status does not retain stale system readings. For a standard build, keep the server package in the sibling `server/` directory beside the desktop executable; for a custom package location, set `GALAXY_SERVER_RUNTIME_DIR` to the server package directory before starting the desktop app. Terminate requests stop only the Galaxy server process.

### Activity

Activity shows the backend connection state, active or recent tool activity, the latest error, and recent agent/server logs. Log source can be selected, and **Follow** can be paused while inspecting older lines. Re-enable Follow to return to new log entries.

### Voice and Chat

Voice records locally from the microphone. Tap the main microphone button to stop a recording and send it for transcription; the stage shows **Recognizing**, then **Thinking**, then **Speaking** while the agent reply is read aloud. The center core is a vector holographic globe with orbital filaments and a sound-reactive halo. While listening, the UI converts the recorder's measured dBFS level to linear loudness and draws the recent measured amplitude history; microphone automatic gain is disabled so soft and loud speech remain visually distinct. During generated TTS playback, the desktop receives a PCM level and 32-band spectrum from the local backend audio stream. The display is resolution independent and uses no graphics dependency. Tap the main button while recognizing to cancel that turn and record again, while thinking to interrupt the agent, or while speaking to stop playback and return to listening. The **Stop voice** button below the microphone immediately silences playback, cancels active capture, ignores an in-flight transcription, and interrupts agent generation; voice stays paused until you tap the microphone to resume. The separate pause button pauses/resumes microphone capture; stopping a recording discards it only when using Pause or leaving Voice.

Open **Settings → Speech recognition language** to choose **Auto**, **Hinglish** (default), **English**, **Hindi**, or another language supported by the backend's installed Faster-Whisper package. Auto appears first and asks Whisper to detect the language. Hinglish also uses automatic detection; it does not force a language or convert the transcript's script. A selected language is saved locally by the backend and applied to the next voice recording.

Transcription uses the backend's local Faster-Whisper model over a loopback-only route. It does not require an API key or send recorded audio to a hosted speech service. Speech model downloads are disabled by default. If the configured model is not installed locally, follow the setup details for `SPEECH_ALLOW_MODEL_DOWNLOAD` and `SPEECH_ASR_MODEL` in the [Configuration guide](configuration.md#voice-input-and-speech-model). Agent responses use the provider selected in **Voice & TTS**; Markdown code blocks and links are omitted or simplified in spoken output. This separate sidebar section lets you inspect provider readiness and monthly use, choose Kokoro, Ollama Phonon, ElevenLabs, or system voice, choose voices/models, set fallback order and monthly limits, and store an ElevenLabs key without showing it back. ElevenLabs is disabled on the app's Free tier; Premium cloud use has app-enforced character and estimated spending caps. If a provider is unavailable or reaches its cap, the backend tries the selected fallbacks and ends with the system voice. Chat remains a separate panel that can be opened from the navigation rail; it supports conversation history and formatted assistant responses, including readable code and tree blocks. Provider setup and cost caveats are in the [Configuration guide](configuration.md#independent-text-to-speech-providers).

### Images, LLM providers, and appearance

**Images** is a dedicated sidebar page for generated images. **LLM Providers** is a dedicated page for current provider/model selection and Ollama model downloads; its provider cards use the bundled provider marks. **Voice & TTS** uses bundled Kokoro, ElevenLabs, Ollama Phonon, system voice, and Galaxy app logos with a contrast backplate for transparent/dark marks. Details are in [LLM Provider Management](llm-provider-management.md). **Style Studio** is now inside **Settings → Appearance**. It offers **Galaxy Default**, **Ice Blue Neon**, **Solar Yellow Neon**, and custom accent/background controls. Changes preview live across the workspace. Theme controls preview across the workspace; available presets and persistence behavior are controlled by the current desktop theme controller.

## UI implementation references

- Workspace composition: `.galaxy/client/lib/screens/main_screen.dart`
- Sidebar: `.galaxy/client/lib/features/workspace/workspace_sidebar.dart`
- Workspace screens: `.galaxy/client/lib/features/workspace/workspace_page.dart`
- Weather dashboard: `.galaxy/client/lib/features/workspace/weather_page.dart`
- Settings dialog and Appearance section: `.galaxy/client/lib/features/settings/presentation/settings_dialog.dart`
- Style Studio controls: `.galaxy/client/lib/features/workspace/style_studio_page.dart`
- LLM provider page: `.galaxy/client/lib/features/workspace/llm_providers_page.dart`
- Theme palette: `.galaxy/client/lib/theme/galaxy_theme.dart`

For speech language and navigation-state details, see [Voice Language & Sidebar Behavior](voice-language-ui.md). For installation, running, and packaging the desktop app, see the [Build & Packaging guide](build.md).
