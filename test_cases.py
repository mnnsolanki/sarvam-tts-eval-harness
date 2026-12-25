# Test cases for the Bulbul v4 Pro listening comparison.
# Each dict has: id, group, compare_key, variant, language_code, speaker, text.
# Clips that share a compare_key are shown side by side on the listening page.

MODEL = "bulbul:v4-pro"

GROUP_TITLES = {
    "A": "Emotions (same sentence, only the tag changes)",
    "B": "Sound tags (with the tag, then with the tag removed)",
    "C": "Do emotional words help? (same tag, flat words vs fitting words)",
    "D": "Voices (same text, only the voice changes)",
    "E": "Writing style (same voice and language)",
}

# Emotion tags allowed on bulbul:v4-pro. Group A uses every tag except lust.
GROUP_A_VARIANTS = [
    ("neutral", ""),
    ("happy", "<happy>"),
    ("sad", "<sad>"),
    ("angry", "<angry>"),
    ("fear", "<fear>"),
    ("whisper", "<whisper>"),
    ("shout", "<shout>"),
    ("confused", "<confused>"),
]

# Same sentence in three languages, with a matching companion-style voice.
GROUP_A_SENTENCES = [
    ("en", "en-IN", "aparna_en_companion", "You are finally here."),
    ("hi", "hi-IN", "ritu_hi_conversation", "तुम आखिरकार आ ही गए।"),
    ("gu", "gu-IN", "ritu_hi_conversation", "તમે આખરે આવી જ ગયા."),
]


def add_case(cases, case_id, group, compare_key, variant, language_code, speaker, text):
    """Append one test case dict to the list."""
    cases.append(
        {
            "id": case_id,
            "group": group,
            "compare_key": compare_key,
            "variant": variant,
            "language_code": language_code,
            "speaker": speaker,
            "text": text,
        }
    )


def build_test_cases():
    """Build the full list of 52 test cases."""
    cases = []

    # Group A: 3 languages x 8 emotion variants = 24 clips
    for lang_short, language_code, speaker, sentence in GROUP_A_SENTENCES:
        compare_key = "A_" + lang_short
        for variant, tag in GROUP_A_VARIANTS:
            text = tag + sentence
            add_case(
                cases,
                case_id="A_" + lang_short + "_" + variant,
                group="A",
                compare_key=compare_key,
                variant=variant,
                language_code=language_code,
                speaker=speaker,
                text=text,
            )

    # Group B: each sound tag with the tag, then with the tag removed = 8 clips
    sound_pairs = [
        (
            "laugh",
            "en-IN",
            "aparna_en_companion",
            "I knew you would forget the cake. [LAUGH] You always do.",
            "I knew you would forget the cake. You always do.",
        ),
        (
            "cry",
            "hi-IN",
            "ritu_hi_conversation",
            "मुझे लगा था सब खत्म हो गया। [CRY] लेकिन तुम लौट आए।",
            "मुझे लगा था सब खत्म हो गया। लेकिन तुम लौट आए।",
        ),
        (
            "sigh",
            "gu-IN",
            "ritu_hi_conversation",
            "આખો દિવસ કામ કર્યું. [SIGH] હવે બસ ઊંઘવું છે.",
            "આખો દિવસ કામ કર્યું. હવે બસ ઊંઘવું છે.",
        ),
        (
            "cough",
            "en-IN",
            "aparna_en_companion",
            "Sorry, [COUGH] can we talk about that later?",
            "Sorry, can we talk about that later?",
        ),
    ]
    for tag_name, language_code, speaker, with_tag, without_tag in sound_pairs:
        compare_key = "B_" + tag_name
        add_case(
            cases,
            case_id="B_" + tag_name + "_with",
            group="B",
            compare_key=compare_key,
            variant="with tag",
            language_code=language_code,
            speaker=speaker,
            text=with_tag,
        )
        add_case(
            cases,
            case_id="B_" + tag_name + "_without",
            group="B",
            compare_key=compare_key,
            variant="without tag",
            language_code=language_code,
            speaker=speaker,
            text=without_tag,
        )

    # Group C: same fear tag, flat words vs fitting words = 6 clips
    word_pairs = [
        (
            "en",
            "en-IN",
            "aparna_en_companion",
            "<fear>The door is open.",
            "<fear>The door... it's open. I locked it!",
        ),
        (
            "hi",
            "hi-IN",
            "ritu_hi_conversation",
            "<fear>दरवाज़ा खुला है।",
            "<fear>दरवाज़ा... खुला है। मैंने खुद बंद किया था!",
        ),
        (
            "gu",
            "gu-IN",
            "ritu_hi_conversation",
            "<fear>દરવાજો ખુલ્લો છે.",
            "<fear>દરવાજો... ખુલ્લો છે. મેં જાતે બંધ કર્યો હતો!",
        ),
    ]
    for lang_short, language_code, speaker, flat_text, fitting_text in word_pairs:
        compare_key = "C_" + lang_short
        add_case(
            cases,
            case_id="C_" + lang_short + "_flat",
            group="C",
            compare_key=compare_key,
            variant="flat words",
            language_code=language_code,
            speaker=speaker,
            text=flat_text,
        )
        add_case(
            cases,
            case_id="C_" + lang_short + "_fitting",
            group="C",
            compare_key=compare_key,
            variant="fitting words",
            language_code=language_code,
            speaker=speaker,
            text=fitting_text,
        )

    # Group D: same text, three voices = 6 clips
    add_voice_cases(
        cases,
        language_code="hi-IN",
        compare_key="D_hi",
        text="<whisper>किसी को मत बताना। आज रात सरप्राइज़ है।",
        speakers=[
            "simran_hi_latenight",
            "ratan_hi_latenight_warm",
            "chandrika_en_stories",
        ],
    )
    add_voice_cases(
        cases,
        language_code="gu-IN",
        compare_key="D_gu",
        text="<happy>નવરાત્રી આવી ગઈ! આજે રાત્રે આપણે ગરબા રમવા જઈશું!",
        speakers=[
            "ritu_hi_conversation",
            "simran_hi_latenight",
            "aparna_en_companion",
        ],
    )

    # Group E: writing-style pairs = 8 clips
    style_pairs = [
        (
            "E_hi_script",
            "hi-IN",
            "ritu_hi_conversation",
            "Devanagari + English",
            "आपका order confirm हो गया है।",
            "Roman Hindi",
            "Aapka order confirm ho gaya hai.",
        ),
        (
            "E_gu_script",
            "gu-IN",
            "ritu_hi_conversation",
            "Gujarati + English",
            "તમારો order confirm થઈ ગયો છે.",
            "Roman Gujarati",
            "Tamaro order confirm thai gayo chhe.",
        ),
        (
            "E_en_place",
            "en-IN",
            "aparna_en_companion",
            "Gujarati place name",
            "Your ticket to વડોદરા is confirmed.",
            "Latin place name",
            "Your ticket to Vadodara is confirmed.",
        ),
        (
            "E_gu_date",
            "gu-IN",
            "ritu_hi_conversation",
            "month name",
            "મીટિંગ 3 November ના રોજ છે.",
            "numeric date",
            "મીટિંગ 3/11 ના રોજ છે.",
        ),
    ]
    for (
        compare_key,
        language_code,
        speaker,
        variant_a,
        text_a,
        variant_b,
        text_b,
    ) in style_pairs:
        add_case(
            cases,
            case_id=compare_key + "_a",
            group="E",
            compare_key=compare_key,
            variant=variant_a,
            language_code=language_code,
            speaker=speaker,
            text=text_a,
        )
        add_case(
            cases,
            case_id=compare_key + "_b",
            group="E",
            compare_key=compare_key,
            variant=variant_b,
            language_code=language_code,
            speaker=speaker,
            text=text_b,
        )

    return cases


def add_voice_cases(cases, language_code, compare_key, text, speakers):
    """Add one Group D clip per speaker."""
    lang_short = compare_key.split("_", 1)[1]
    for speaker in speakers:
        add_case(
            cases,
            case_id="D_" + lang_short + "_" + speaker,
            group="D",
            compare_key=compare_key,
            variant=speaker,
            language_code=language_code,
            speaker=speaker,
            text=text,
        )


# The harness imports this list.
TEST_CASES = build_test_cases()
