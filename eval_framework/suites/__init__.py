"""Collect every dimension suite into one ordered case list."""

from eval_framework.suites import emotion, hard_parts, language, paralinguistic, voices

DIMENSIONS = {
    "D1": emotion.DIMENSION,
    "D2": hard_parts.DIMENSION,
    "D3": language.DIMENSION,
    "D4": voices.DIMENSION,
    "D5": paralinguistic.DIMENSION,
}


def load_all_cases():
    cases = []
    cases.extend(emotion.build_cases())
    cases.extend(hard_parts.build_cases())
    cases.extend(language.build_cases())
    cases.extend(voices.build_cases())
    cases.extend(paralinguistic.build_cases())
    return cases


ALL_CASES = load_all_cases()
