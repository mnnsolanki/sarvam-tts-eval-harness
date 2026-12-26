"""Shared constants for the expressive TTS evaluation harness."""

MODEL = "bulbul:v4-pro"
TIMEOUT_SECONDS = 90
MAX_CHARS = 500
MAX_RETRIES = 3
RETRY_STATUSES = {429, 503, 504}
STOP_STATUSES = {401, 403, 422}

EMOTION_TAGS = [
    "happy",
    "sad",
    "angry",
    "fear",
    "confused",
    "lust",
    "whisper",
    "shout",
]
SOUND_TAGS = ["LAUGH", "CRY", "SIGH", "COUGH"]

# Voices already used successfully with this model in the listening harness.
VOICE_EN = "aparna_en_companion"
VOICE_HI = "ritu_hi_conversation"
VOICE_GU = "ritu_hi_conversation"

CSV_COLUMNS = [
    "dimension",
    "test_id",
    "input_text",
    "emotion",
    "sound_tag",
    "language",
    "voice",
    "audio_path",
    "warnings",
    "notes",
    "take",
    "status",
    "request_id",
    "error",
]
