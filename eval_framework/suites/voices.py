"""Dimension 4: Voice and style controllability.

Rationale (controllability evaluation):
If the same emotional text is spoken by companion, suspense, narration, and ads
voices, a listener can separate speaker identity from the requested affect.
A controllable model should keep the emotion while changing timbre and use-case
style. Cross-language reuse of a voice is included because personas are not
equally strong outside their primary language.
"""

from eval_framework.suites.common import make_case

DIMENSION = "D4_voices"

EN_TEXT = "<fear>Stay quiet. Someone is still in the house."
HI_TEXT = "<whisper>किसी को मत बताना। आज रात सरप्राइज़ है।"

EN_VOICES = [
    ("companion", "aparna_en_companion"),
    ("suspense", "varun_en_suspense"),
    ("narration", "shubh_en_narration"),
    ("ads", "shubh_en_ads"),
]
HI_VOICES = [
    ("companion", "ritu_hi_conversation"),
    ("suspense", "mukul_hi_suspense"),
    ("narration", "roopa_hi_narration"),
    ("ads", "ishita_hi_ads"),
]


def build_cases():
    cases = []
    for style, speaker in EN_VOICES:
        cases.append(
            make_case(
                DIMENSION,
                test_id="d4_en_" + style,
                text=EN_TEXT,
                language_code="en-IN",
                speaker=speaker,
                emotion="fear",
                notes=(
                    "English "
                    + style
                    + " voice on the same fear line. Score whether fear survives the style change."
                ),
                critical=(style == "companion"),
            )
        )
    for style, speaker in HI_VOICES:
        cases.append(
            make_case(
                DIMENSION,
                test_id="d4_hi_" + style,
                text=HI_TEXT,
                language_code="hi-IN",
                speaker=speaker,
                emotion="whisper",
                notes=(
                    "Hindi "
                    + style
                    + " voice on the same whisper line. Score whisper quality and speaker identity."
                ),
            )
        )
    return cases
