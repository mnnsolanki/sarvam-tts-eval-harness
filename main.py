# Entry point for the expressive TTS evaluation harness.
# Examples:
#   uv run python main.py --dummy --limit 3
#   uv run python main.py --limit 1
#   uv run python main.py --dimension D2

from eval_harness import main

if __name__ == "__main__":
    raise SystemExit(main())
