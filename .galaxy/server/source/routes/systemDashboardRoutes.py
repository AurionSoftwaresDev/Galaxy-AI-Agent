from fastapi import APIRouter

from source.controllers.serverControllers.systemDashboard import (
    connection_status,
    discover_mcp_server,
    environment_status,
    migrate_legacy_credentials,
    read_recent_logs,
    remove_environment_value,
    reveal_environment_value,
    speak_speech_response,
    speech_language_preferences,
    speech_playback_activity,
    stop_speech_response,
    system_usage,
    tools_catalog,
    transcribe_speech_audio,
    tts_status,
    update_environment_value,
    update_speech_language,
    update_tts_credential,
    update_tts_settings,
    update_weather_location_preference,
    weather_location_preference,
    weather_snapshot,
)

systemDashboardRouter = APIRouter(prefix = "/system", tags = ["Desktop dashboard"])

systemDashboardRouter.get("/usage") (
    system_usage
)

systemDashboardRouter.get("/tools") (
    tools_catalog
)

systemDashboardRouter.get("/connections") (
    connection_status
)

systemDashboardRouter.post("/mcp/discover") (
    discover_mcp_server
)

systemDashboardRouter.post("/speech/transcribe") (
    transcribe_speech_audio
)

systemDashboardRouter.get("/speech/preferences") (
    speech_language_preferences
)

systemDashboardRouter.put("/speech/preferences") (
    update_speech_language
)

systemDashboardRouter.post("/speech/speak") (
    speak_speech_response
)

systemDashboardRouter.post("/speech/stop") (
    stop_speech_response
)

systemDashboardRouter.get("/speech/activity") (
    speech_playback_activity
)

systemDashboardRouter.get("/tts") (
    tts_status
)

systemDashboardRouter.put("/tts") (
    update_tts_settings
)

systemDashboardRouter.put("/tts/credential") (
    update_tts_credential
)

systemDashboardRouter.get("/logs") (
    read_recent_logs
)

systemDashboardRouter.get("/environment") (
    environment_status
)

systemDashboardRouter.put("/environment") (
    update_environment_value
)

systemDashboardRouter.post("/environment/reveal") (
    reveal_environment_value
)
systemDashboardRouter.post("/environment/remove") (
    remove_environment_value
)

systemDashboardRouter.post("/environment/migrate") (
    migrate_legacy_credentials
)

systemDashboardRouter.get("/weather") (
    weather_snapshot
)

systemDashboardRouter.get("/weather/location") (
    weather_location_preference
)

systemDashboardRouter.put("/weather/location") (
    update_weather_location_preference
)
