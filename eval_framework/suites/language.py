"""Dimension 3: Language, script, and code-mixing robustness.

Rationale (multilingual / responsible TTS evaluation):
A usable Indic TTS system must keep meaning stable when the same sentence is
written in native script, romanized script, or English, and when English words
are mixed into Hindi or Gujarati. Parallel items make those contrasts audible
without changing the speaker or the requested content.
"""

from eval_framework.suites.common import make_case

DIMENSION = "D3_language"


def build_cases():
    cases = []

    parallels = [
        (
            "d3_en_docs",
            "en-IN",
            "Please send the documents before Friday evening.",
            "English parallel sentence. Reference for the Hindi and Gujarati versions.",
        ),
        (
            "d3_hi_docs_native",
            "hi-IN",
            "कृपया शुक्रवार शाम से पहले दस्तावेज़ भेज दें।",
            "Hindi native script parallel. Score intelligibility and natural phrasing.",
        ),
        (
            "d3_hi_docs_roman",
            "hi-IN",
            "Kripya shukravaar shaam se pehle documents bhej dein.",
            "Romanized Hindi parallel. Compare against the Devanagari clip.",
        ),
        (
            "d3_gu_docs_native",
            "gu-IN",
            "કૃપા કરીને શુક્રવાર સાંજ પહેલાં દસ્તાવેજો મોકલો.",
            "Gujarati native script parallel.",
        ),
        (
            "d3_gu_docs_roman",
            "gu-IN",
            "Krupa karine shukravaar saanj pahela dastavejo moklo.",
            "Romanized Gujarati parallel. Compare against the native-script clip.",
        ),
        (
            "d3_hi_codemix",
            "hi-IN",
            "Please documents Friday शाम तक भेज दो, urgent है।",
            "Hindi-English code-mix. Score language switching and English word pronunciation.",
        ),
        (
            "d3_gu_codemix",
            "gu-IN",
            "Please documents Friday સાંજ સુધી મોકલો, urgent છે.",
            "Gujarati-English code-mix. Same robustness check as the Hindi item.",
        ),
        (
            "d3_hi_order_native",
            "hi-IN",
            "आपका order confirm हो गया है।",
            "Common Hindi code-mixed service line in native script.",
        ),
        (
            "d3_hi_order_roman",
            "hi-IN",
            "Aapka order confirm ho gaya hai.",
            "Same service line in romanized Hindi.",
        ),
        (
            "d3_gu_order_native",
            "gu-IN",
            "તમારો order confirm થઈ ગયો છે.",
            "Common Gujarati code-mixed service line in native script.",
        ),
        (
            "d3_gu_order_roman",
            "gu-IN",
            "Tamaro order confirm thai gayo chhe.",
            "Same service line in romanized Gujarati.",
        ),
    ]
    for test_id, language_code, text, notes in parallels:
        cases.append(
            make_case(
                DIMENSION,
                test_id=test_id,
                text=text,
                language_code=language_code,
                notes=notes,
            )
        )
    return cases
