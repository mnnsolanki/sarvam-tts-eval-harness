"""Helpers for building evaluation cases.

Each case is a dict so the runner can stay a simple loop. The `notes` field
records why the item exists, which is the evaluation rationale a listener or
reviewer should keep in mind when scoring the clip.
"""

from eval_framework.config import VOICE_EN, VOICE_GU, VOICE_HI


def voice_for(language_code):
    if language_code == "en-IN":
        return VOICE_EN
    if language_code == "gu-IN":
        return VOICE_GU
    return VOICE_HI


def make_case(
    dimension,
    test_id,
    text,
    language_code,
    notes,
    speaker=None,
    emotion="",
    sound_tag="",
    critical=False,
):
    """Create one evaluation item."""
    return {
        "dimension": dimension,
        "test_id": test_id,
        "input_text": text,
        "emotion": emotion,
        "sound_tag": sound_tag,
        "language": language_code,
        "voice": speaker or voice_for(language_code),
        "notes": notes,
        "critical": critical,
    }
