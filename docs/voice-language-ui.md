# Voice language and sidebar behavior

> **Galaxy AI Documentation Hub**: [🏠 Root README / Master Index](../README.md) • [📂 Docs Directory](./)

For the complete voice screen and settings flow, see the [Desktop UI guide](desktop-ui.md#voice-and-chat). Recognition configuration is in the [Configuration guide](configuration.md#voice-input-and-speech-model).


## Language picker

The desktop speech recognition language picker uses the backend-provided language catalog. It shows the language's commonly associated flag, readable name, and recognition code; `Auto` uses a globe and `Hinglish` uses India's flag because the mode focuses on Hindi-English speech. The picker does not hard-code the available language list.

## Navigation and voice state

Sidebar navigation changes the visible workspace only. It does not mute/unmute the microphone, start listening, or reset an active speaking/thinking/paused state. Voice controls remain explicit actions in the voice workspace. Opening Chat still follows the existing chat interaction behavior.
