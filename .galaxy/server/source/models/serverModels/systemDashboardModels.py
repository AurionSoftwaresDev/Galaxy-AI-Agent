"""Request models for local desktop dashboard routes."""

from typing import Literal

from pydantic import BaseModel, Field


class EnvironmentValueUpdate(BaseModel):

    name : str = Field(min_length = 1, max_length = 80, pattern = r"^[A-Z][A-Z0-9_]*$")

    nonce : str = Field(min_length = 1, max_length = 64)

    ciphertext : str = Field(min_length = 1, max_length = 16384)


class CredentialMigrationRequest(BaseModel):

    confirmed : bool


class EnvironmentValueRequest(BaseModel):

    name : str = Field(min_length = 1, max_length = 80, pattern = r"^[A-Z][A-Z0-9_]*$")


class MCPDiscoveryRequest(BaseModel):

    server_name : str = Field(min_length = 1, max_length = 80, pattern = r"^[A-Za-z0-9_-]+$")


class WeatherLocationPreferenceUpdate(BaseModel):

    mode : Literal["device", "place", "denied"]

    query : str | None = Field(default = None, max_length = 120)

    latitude : float | None = Field(default = None, ge = -90, le = 90)

    longitude : float | None = Field(default = None, ge = -180, le = 180)


class SpeechSynthesisRequest(BaseModel):

    text : str = Field(
        min_length = 1,
        max_length = 12_000,
    )


class SpeechLanguageUpdate(BaseModel):

    language : str = Field(
        min_length = 2,
        max_length = 12,
        pattern = r"^[a-z-]+$",
    )


class TTSSettingsUpdate(BaseModel):

    provider : str | None = Field(
        default = None, 
        max_length = 40
    )
    
    tier : str | None = Field(
        default = None, 
        max_length = 16
    )
    
    fallbacks : list[str] | None = None
    
    kokoro_voice : str | None = Field(
        default = None, 
        max_length = 80
    )
    
    ollama_base_url : str | None = Field(
        default = None, 
        max_length = 500
    )
    
    ollama_model : str | None = Field(
        default = None, 
        max_length = 120
    )
    
    ollama_voice : str | None = Field(
        default = None, 
        max_length = 80
    )
    
    elevenlabs_model : str | None = Field(
        default = None, 
        max_length = 120
    )
    
    elevenlabs_voice_id : str | None = Field(
        default = None, 
        max_length = 120
    )
    
    free_monthly_characters : int | None = Field(
        default = None, 
        ge = 0, 
        le = 10_000_000
    )
    
    premium_monthly_characters : int | None = Field(
        default = None, 
        ge = 0, 
        le = 10_000_000
    )
    
    premium_monthly_local_characters : int | None = Field(
        default = None, 
        ge = 0, 
        le = 100_000_000
    )
    
    premium_monthly_spend_usd : float | None = Field(
        default = None, 
        ge = 0, 
        le = 100
    )
    
    tts_max_chars : int | None = Field(
        default = None, 
        ge = 100, 
        le = 12_000
    )


class TTSCredentialUpdate(BaseModel):

    elevenlabs_api_key : str = Field(
        min_length = 1, 
        max_length = 500
    )
