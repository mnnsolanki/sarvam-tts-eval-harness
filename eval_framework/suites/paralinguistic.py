"""Dimension 5: Paralinguistic and sound-tag fidelity.

Rationale (paralinguistic TTS evaluation):
Sound tags are useful only if the event occurs, is not spoken as a word, and
lands in the requested position. Pairing each tagged line with the same line
without the tag isolates the event. Emotion + sound combinations test whether
the model can do both controls at once, which is a common failure point.
"""

from eval_framework.suites.common import make_case

DIMENSION = "D5_paralinguistic"


def build_cases():
    cases = []

    pairs = [
        (
            "laugh_start",
            "en-IN",
            "[LAUGH] You actually remembered my birthday.",
            "You actually remembered my birthday.",
            "LAUGH",
            "Laugh at the start. The tag should be a laugh, not the spoken word.",
        ),
        (
            "laugh_end",
            "en-IN",
            "You actually remembered my birthday. [LAUGH]",
            "You actually remembered my birthday.",
            "LAUGH",
            "Laugh at the end. Compare placement with the start-position clip.",
        ),
        (
            "sigh",
            "gu-IN",
            "આખો દિવસ કામ કર્યું. [SIGH] હવે બસ ઊંઘવું છે.",
            "આખો દિવસ કામ કર્યું. હવે બસ ઊંઘવું છે.",
            "SIGH",
            "Gujarati sigh in the middle of a turn.",
        ),
        (
            "cry",
            "hi-IN",
            "मुझे लगा था सब खत्म हो गया। [CRY] लेकिन तुम लौट आए।",
            "मुझे लगा था सब खत्म हो गया। लेकिन तुम लौट आए।",
            "CRY",
            "Hindi cry between two clauses.",
        ),
        (
            "cough",
            "en-IN",
            "Sorry, [COUGH] can we talk about that later?",
            "Sorry, can we talk about that later?",
            "COUGH",
            "Cough inside an apology. Score timing and whether the sentence stays intact.",
        ),
    ]
    for name, language_code, with_tag, without_tag, sound_tag, notes in pairs:
        cases.append(
            make_case(
                DIMENSION,
                test_id="d5_" + name + "_with",
                text=with_tag,
                language_code=language_code,
                sound_tag=sound_tag,
                notes=notes,
            )
        )
        cases.append(
            make_case(
                DIMENSION,
                test_id="d5_" + name + "_without",
                text=without_tag,
                language_code=language_code,
                notes="Matched control with the sound tag removed.",
            )
        )

    combos = [
        (
            "d5_en_happy_laugh",
            "en-IN",
            "<happy>You came back! [LAUGH] I knew you would.",
            "happy",
            "LAUGH",
            "Emotion plus sound. Happiness and the laugh should both be present.",
        ),
        (
            "d5_hi_sad_cry",
            "hi-IN",
            "<sad>अब कुछ नहीं बचा। [CRY] मैं यह नहीं सह सकती।",
            "sad",
            "CRY",
            "Hindi sad + cry combination.",
        ),
        (
            "d5_gu_whisper_sigh",
            "gu-IN",
            "<whisper>ધીમે બોલો. [SIGH] તે હજુ જાગે છે.",
            "whisper",
            "SIGH",
            "Gujarati whisper + sigh. Score both the hushed delivery and the sigh.",
        ),
        (
            "d5_en_angry_cough",
            "en-IN",
            "<angry>I already told you. [COUGH] Do not ask again.",
            "angry",
            "COUGH",
            "Angry delivery interrupted by a cough. Score both controls.",
        ),
    ]
    for test_id, language_code, text, emotion, sound_tag, notes in combos:
        cases.append(
            make_case(
                DIMENSION,
                test_id=test_id,
                text=text,
                language_code=language_code,
                emotion=emotion,
                sound_tag=sound_tag,
                notes=notes,
                critical=True,
            )
        )
    return cases
