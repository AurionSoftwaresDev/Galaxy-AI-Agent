"""Platform-specific script snippets used by the system voice adapter."""

WINDOWS_SYSTEM_SPEECH_SCRIPT: str = r"""
[Console]::InputEncoding = [System.Text.Encoding]::UTF8
Add-Type -AssemblyName System.Speech
$synth = New-Object System.Speech.Synthesis.SpeechSynthesizer
$lang = $env:SPEECH_TTS_LANG
$voice = $synth.GetInstalledVoices() | Where-Object { $_.Enabled -and $_.VoiceInfo.Culture.Name -like "$lang*" } | Select-Object -First 1
if ($voice) { $synth.SelectVoice($voice.VoiceInfo.Name) }
$synth.Speak([Console]::In.ReadToEnd())
"""
