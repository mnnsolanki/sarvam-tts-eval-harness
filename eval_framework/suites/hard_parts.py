"""Dimension 2: Hard-part and complex content accuracy.

Rationale (hard-part TTS protocols):
Modern TTS benchmarks isolate tokens that listeners notice immediately when
wrong: dates, phone numbers, prices, OTPs, abbreviations, and proper nouns.
Numeric and lexical forms are paired so a reviewer can hear whether the model
normalises them to the same spoken form. Native-script vs romanized Indian
names/places tests whether pronunciation depends on spelling rather than identity.
"""

from eval_framework.suites.common import make_case

DIMENSION = "D2_hard_parts"


def build_cases():
    cases = []

    date_pairs = [
        (
            "en",
            "en-IN",
            "The meeting is on 3 November 2026.",
            "The meeting is on 03/11/2026.",
        ),
        (
            "hi",
            "hi-IN",
            "मीटिंग 3 November को है।",
            "मीटिंग 03/11/2026 को है।",
        ),
        (
            "gu",
            "gu-IN",
            "મીટિંગ 3 November ના રોજ છે.",
            "મીટિંગ 3/11 ના રોજ છે.",
        ),
    ]
    for lang_short, language_code, lexical, numeric in date_pairs:
        cases.append(
            make_case(
                DIMENSION,
                test_id="d2_" + lang_short + "_date_lexical",
                text=lexical,
                language_code=language_code,
                notes="Lexical date. Score month name, day, and year reading.",
            )
        )
        cases.append(
            make_case(
                DIMENSION,
                test_id="d2_" + lang_short + "_date_numeric",
                text=numeric,
                language_code=language_code,
                notes="Numeric date. Compare with the lexical pair for the same calendar day.",
            )
        )

    hard_items = [
        (
            "d2_en_phone",
            "en-IN",
            "Please call me on 98765 43210 after lunch.",
            "Phone number. Score digit grouping and whether any digit is skipped.",
        ),
        (
            "d2_hi_phone",
            "hi-IN",
            "कृपया दोपहर के बाद 98765 43210 पर कॉल करें।",
            "Hindi phone number. Score whether digits stay intelligible in a Hindi carrier.",
        ),
        (
            "d2_en_price",
            "en-IN",
            "The total is ₹1,249.50, including GST.",
            "Price with currency, thousands separator, decimal, and abbreviation.",
        ),
        (
            "d2_hi_price",
            "hi-IN",
            "कुल राशि ₹1,249.50 है, GST मिलाकर।",
            "Hindi price. Score rupee amount and the spoken form of GST.",
        ),
        (
            "d2_en_otp",
            "en-IN",
            "Your OTP is 004821. It expires in 10 minutes.",
            "Leading-zero code. A dropped zero is a hard failure.",
        ),
        (
            "d2_en_abbrev",
            "en-IN",
            "The KYC form and IFSC code are on page 2.",
            "Abbreviations. Score whether KYC and IFSC are spoken as letters.",
        ),
        (
            "d2_en_name_latin",
            "en-IN",
            "Please welcome Ananya Desai from Vadodara.",
            "Romanized Indian name and place. Baseline pronunciation.",
        ),
        (
            "d2_en_name_native",
            "en-IN",
            "Please welcome अनन्या देसाई from વડોદરા.",
            "Same identity in native scripts. Compare with the romanized pair.",
        ),
        (
            "d2_hi_name_native",
            "hi-IN",
            "अनन्या देसाई वडोदरा से आई हैं।",
            "Hindi carrier with a native-script personal name and place.",
        ),
        (
            "d2_hi_name_roman",
            "hi-IN",
            "Ananya Desai Vadodara se aayi hain.",
            "Romanized Hindi with the same name and place. Score script robustness.",
        ),
        (
            "d2_gu_name_native",
            "gu-IN",
            "અનન્યા દેસાઈ વડોદરાથી આવ્યા છે.",
            "Gujarati native-script name and place.",
        ),
        (
            "d2_gu_name_roman",
            "gu-IN",
            "Ananya Desai Vadodarathi aavya chhe.",
            "Romanized Gujarati with the same name and place.",
        ),
    ]
    for test_id, language_code, text, notes in hard_items:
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
