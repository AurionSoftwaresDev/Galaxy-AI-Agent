"""Data models returned by the independent TTS provider runtime."""

from dataclasses import dataclass


@dataclass
class ProviderResult:
    success : bool
    provider : str
    message : str
    fallback : bool = False
