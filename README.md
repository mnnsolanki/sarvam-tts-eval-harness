# sarvam-tts-eval-harness

A small Python harness for comparing Sarvam **bulbul:v4-pro** clips in English, Hindi and Gujarati. It saves `.wav` files and builds a local HTML page where you can play the clips side by side.

## Setup

1. Install [uv](https://docs.astral.sh/uv/) if needed.
2. From this folder:

```bash
uv sync
```

3. Put your Sarvam key in `.env`:

```bash
API_KEY="your_sarvam_api_key"
```

## Run

Check the listening page with silent dummy audio (no API calls):

```bash
uv run python run_tests.py --dummy
```

Generate one real clip as an access check:

```bash
uv run python run_tests.py --limit 1
```

Generate every clip, then open `outputs/report.html` by double-clicking it:

```bash
uv run python run_tests.py
```

Useful options:

- `--only A` — run one group (`A` to `E`)
- `--limit 1` — generate only the first N clips
- `--takes 3` — several takes per test, saved and shown separately
- `--force` — regenerate clips even if matching files already exist
- `--dummy` — skip the API and write silent wav files

`python main.py` accepts the same options.

Clips are saved as `outputs/<id>.wav`. Results go to `outputs/results.json`. The page never includes the API key.
