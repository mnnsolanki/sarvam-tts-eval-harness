# sarvam-tts-eval-harness

Evaluation harness for Sarvam **bulbul:v4-pro**. It generates clips across five listening dimensions, logs warnings and request IDs, and writes a CSV for review.

The earlier side-by-side listening page is still available through `run_tests.py`.

## Dimensions

- **D1 Emotion** — same sentence, different emotion tags
- **D2 Hard parts** — dates, phones, prices, OTPs, names, abbreviations
- **D3 Language** — native script, romanized script, and code-mix
- **D4 Voices** — same emotion, different speaker styles
- **D5 Sounds** — laugh, sigh, cry, cough, including emotion + sound combinations

## Setup

```bash
uv sync
```

Put your key in `.env`. The evaluation harness prefers `SARVAM_API_KEY` and also accepts `API_KEY`. The older `run_tests.py` page still reads `API_KEY`.

```bash
SARVAM_API_KEY="your_sarvam_api_key"
```

## Run the evaluation harness

`python main.py` accepts the same options as `eval_harness.py`.

Offline check with silent audio:

```bash
uv run python eval_harness.py --dummy --limit 3
```

One real clip:

```bash
uv run python eval_harness.py --limit 1
```

Full run:

```bash
uv run python eval_harness.py
```

Useful options:

- `--dimension D1` — run one dimension (`D1` to `D5`)
- `--only-critical` — only items marked for extra takes
- `--takes 1` / `--critical-takes 3`
- `--limit 1` — generate only the first N clips
- `--force` — regenerate existing clips
- `--list` — print selected test IDs
- `--dummy` — skip the API

Outputs go to `eval_outputs/audio/`, `eval_outputs/results.csv`, and `eval_outputs/results.json`. The CSV includes dimension, test_id, input_text, emotion, sound_tag, language, voice, audio_path, warnings, notes, take, status, request_id, and error. The API key is never written to those files.

After a full run, open `eval_outputs/presentation.html` to play the key clips while recording. Keep that file next to `eval_outputs/audio/`. Generated audio and reports stay local and are gitignored.

## Older listening comparison

```bash
uv run python run_tests.py
```

Then open `outputs/report.html`.
