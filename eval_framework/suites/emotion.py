"""Dimension 1: Emotional expressiveness and consistency.

Rationale (EmergentTTS-Eval / emotion TTS practice):
Expressive models are judged on whether a requested emotion is audible, stays
stable across a turn, and does not leak into the wrong sentence. Strength and
fade matter because a tag that only colours the first few words is weaker than
one that holds. Closing tags and multi-sentence switches test whether the model
can start and stop an emotion on cue. Critical items are marked for extra takes
because emotion generation is stochastic.
"""

from eval_framework.config import EMOTION_TAGS
from eval_framework.suites.common import make_case

DIMENSION = "D1_emotion"

# Neutral carrier sentences. The only intended change is the emotion tag.
CARRIERS = [
    ("en", "en-IN", "I need you to listen to me carefully."),
    ("hi", "hi-IN", "मुझे ध्यान से सुनो।"),
    ("gu", "gu-IN", "મને ધ્યાનથી સાંભળો."),
]


def build_cases():
    cases = []

    # Controlled tag sweep: same words, one emotion at a time.
    for lang_short, language_code, sentence in CARRIERS:
        cases.append(
            make_case(
                DIMENSION,
                test_id="d1_" + lang_short + "_neutral",
                text=sentence,
                language_code=language_code,
                notes="Untagged baseline. Compare every emotion clip against this read.",
                critical=(lang_short == "en"),
            )
        )
        for emotion in EMOTION_TAGS:
            cases.append(
                make_case(
                    DIMENSION,
                    test_id="d1_" + lang_short + "_" + emotion,
                    text="<" + emotion + ">" + sentence,
                    language_code=language_code,
                    emotion=emotion,
                    notes=(
                        "Controlled emotion tag test. Score whether <"
                        + emotion
                        + "> is audible and matches the requested affect."
                    ),
                    critical=(lang_short == "en"),
                )
            )

    # Strength: same tag, mild vs lexically intense wording.
    strength_items = [
        (
            "en",
            "en-IN",
            "<happy>We won the match.",
            "<happy>We won the match! I still cannot believe it!",
        ),
        (
            "hi",
            "hi-IN",
            "<fear>दरवाज़ा खुला है।",
            "<fear>दरवाज़ा... खुला है। मैंने खुद बंद किया था!",
        ),
        (
            "gu",
            "gu-IN",
            "<sad>આજે હું એકલો છું.",
            "<sad>આજે હું એકલો છું. કોઈએ ફોન પણ નથી કર્યો.",
        ),
    ]
    for lang_short, language_code, mild, strong in strength_items:
        emotion = mild[1 : mild.index(">")]
        cases.append(
            make_case(
                DIMENSION,
                test_id="d1_" + lang_short + "_strength_mild",
                text=mild,
                language_code=language_code,
                emotion=emotion,
                notes="Emotion strength, mild wording. The tag is present but the words are flat.",
            )
        )
        cases.append(
            make_case(
                DIMENSION,
                test_id="d1_" + lang_short + "_strength_strong",
                text=strong,
                language_code=language_code,
                emotion=emotion,
                notes="Emotion strength, fitting wording. Score whether intensity rises with the text.",
            )
        )

    # Fade: emotion is requested only at the start, then the sentence turns practical.
    fade_items = [
        ("en", "en-IN", "<sad>I thought you had left. Anyway, the train is at six."),
        ("hi", "hi-IN", "<sad>मुझे लगा तुम चले गए। खैर, ट्रेन छह बजे है।"),
        ("gu", "gu-IN", "<sad>મને લાગ્યું તમે જતા રહ્યા. ઠીક છે, ટ્રેન છ વાગ્યે છે."),
    ]
    for lang_short, language_code, text in fade_items:
        cases.append(
            make_case(
                DIMENSION,
                test_id="d1_" + lang_short + "_fade",
                text=text,
                language_code=language_code,
                emotion="sad",
                notes="Emotion fade. Check whether sadness holds, softens, or wrongly colours the practical second clause.",
                critical=True,
            )
        )

    # Closing tags: emotion should stop when the closer appears.
    close_items = [
        ("en", "en-IN", "<angry>Do not touch that.</angry> Now sit down and wait."),
        ("hi", "hi-IN", "<angry>उसे मत छुओ।</angry> अब बैठो और इंतज़ार करो।"),
        ("gu", "gu-IN", "<angry>એને અડશો નહીં.</angry> હવે બેસો અને રાહ જુઓ."),
    ]
    for lang_short, language_code, text in close_items:
        cases.append(
            make_case(
                DIMENSION,
                test_id="d1_" + lang_short + "_closing_tag",
                text=text,
                language_code=language_code,
                emotion="angry",
                notes="Closing tag. Anger should apply to the first sentence and release before the instruction.",
            )
        )

    # Multi-sentence consistency vs an intentional emotion switch.
    cases.append(
        make_case(
            DIMENSION,
            test_id="d1_en_consistent_happy",
            text="<happy>The results are in. We actually did it.",
            language_code="en-IN",
            emotion="happy",
            notes="Multi-sentence consistency. Happiness should remain stable across both sentences.",
            critical=True,
        )
    )
    cases.append(
        make_case(
            DIMENSION,
            test_id="d1_en_switch_happy_fear",
            text="<happy>The results are in.</happy> <fear>Wait, this cannot be right.",
            language_code="en-IN",
            emotion="happy,fear",
            notes="Emotion switch. The second sentence should leave happiness and become fearful.",
            critical=True,
        )
    )
    cases.append(
        make_case(
            DIMENSION,
            test_id="d1_hi_consistent_sad",
            text="<sad>घर बहुत शांत है। कोई आवाज़ नहीं आ रही।",
            language_code="hi-IN",
            emotion="sad",
            notes="Hindi multi-sentence consistency under one sad tag.",
        )
    )
    return cases
