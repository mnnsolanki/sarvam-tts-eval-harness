"""
Expressive TTS evaluation harness for Sarvam bulbul:v4-pro.

Methodology
-----------
This harness follows current TTS evaluation practice rather than a single MOS
score. Items are grouped into five dimensions:

1. Emotional expressiveness and consistency (EmergentTTS-Eval style controls)
2. Hard-part accuracy for dates, numbers, codes, names, and abbreviations
3. Language, script, and code-mixing robustness
4. Voice and style controllability on the same emotional text
5. Paralinguistic sound-tag fidelity, including emotion + sound combinations

How to interpret results
------------------------
The script does not assign automatic quality scores. It generates audio, logs
API warnings / request IDs / errors, and writes eval_outputs/results.csv.
Listen to clips that share a contrast (same text, different tag, script, or
voice). A useful clip is intelligible, matches the requested emotion or sound,
keeps hard-part content correct, and stays stable across extra takes of
critical items. Failures are rows with status=error or a non-empty warnings
field.

Run
---
    uv run python eval_harness.py --dummy --limit 3
    uv run python eval_harness.py --limit 1
    uv run python eval_harness.py --dimension D1
    uv run python eval_harness.py
"""

import argparse
import sys

from eval_framework.suites import ALL_CASES, DIMENSIONS
from eval_framework.runner import run, selected_cases


def parse_args():
    parser = argparse.ArgumentParser(
        description="Evaluate Sarvam bulbul:v4-pro across five TTS dimensions."
    )
    parser.add_argument(
        "--dimension",
        choices=sorted(DIMENSIONS),
        help="Run one dimension only, for example D1",
    )
    parser.add_argument("--limit", type=int, help="Generate at most this many clips")
    parser.add_argument(
        "--takes",
        type=int,
        default=1,
        help="Takes for ordinary items (default: 1)",
    )
    parser.add_argument(
        "--critical-takes",
        type=int,
        default=3,
        help="Takes for critical items (default: 3)",
    )
    parser.add_argument(
        "--only-critical",
        action="store_true",
        help="Run only items marked critical",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Regenerate clips even if matching files already exist",
    )
    parser.add_argument(
        "--dummy",
        action="store_true",
        help="Write silent wav files and skip the API",
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="Print the selected cases and exit",
    )
    args = parser.parse_args()
    if args.takes < 1 or args.critical_takes < 1:
        parser.error("--takes and --critical-takes must be 1 or more")
    if args.limit is not None and args.limit < 1:
        parser.error("--limit must be 1 or more")
    return args


def main():
    args = parse_args()
    cases = selected_cases(ALL_CASES, args.dimension, args.only_critical)
    print("Model: bulbul:v4-pro")
    print("Cases selected: " + str(len(cases)))
    if args.list:
        for case in cases:
            flag = " critical" if case["critical"] else ""
            print(case["test_id"] + "  " + case["dimension"] + flag)
        return 0
    if args.dummy:
        print("Dummy mode: no API calls.")
    return run(
        cases,
        takes=args.takes,
        critical_takes=args.critical_takes,
        limit=args.limit,
        force=args.force,
        dummy=args.dummy,
    )


if __name__ == "__main__":
    sys.exit(main())
