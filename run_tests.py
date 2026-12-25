# Simple harness: generate Bulbul v4 Pro clips, then write a listening page.
# Beginner-friendly on purpose: functions and loops, no classes.

import argparse
import base64
import json
import os
import sys
import time
import wave
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path

from dotenv import load_dotenv
from sarvamai import SarvamAI
from sarvamai.core.api_error import ApiError

from test_cases import GROUP_TITLES, MODEL, TEST_CASES

OUTPUT_DIR = Path("outputs")
RESULTS_PATH = OUTPUT_DIR / "results.json"
REPORT_PATH = OUTPUT_DIR / "report.html"
MAX_CHARS = 500
RETRY_STATUSES = {429, 503, 504}
STOP_STATUSES = {401, 403, 422}
MAX_RETRIES = 3


def parse_args():
    parser = argparse.ArgumentParser(
        description="Generate Bulbul v4 Pro clips and a listening page."
    )
    parser.add_argument("--only", choices=["A", "B", "C", "D", "E"], help="Run one group")
    parser.add_argument("--limit", type=int, help="Generate at most this many clips")
    parser.add_argument(
        "--takes",
        type=int,
        default=1,
        help="How many takes to generate for each test (default: 1)",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Regenerate clips even if matching files already exist",
    )
    parser.add_argument(
        "--dummy",
        action="store_true",
        help="Write silent dummy wav files and skip the API (for page checks)",
    )
    args = parser.parse_args()
    if args.takes < 1:
        parser.error("--takes must be 1 or more")
    if args.limit is not None and args.limit < 1:
        parser.error("--limit must be 1 or more")
    return args


def load_previous_results():
    """Load outputs/results.json if it exists."""
    if not RESULTS_PATH.exists():
        return {}
    with RESULTS_PATH.open(encoding="utf-8") as handle:
        data = json.load(handle)
    previous = {}
    for clip in data.get("clips", []):
        previous[clip["id"]] = clip
    return previous


def save_results(clips, dummy):
    """Write all clip results. Never stores the API key."""
    payload = {
        "model": MODEL,
        "dummy": dummy,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "clips": clips,
    }
    with RESULTS_PATH.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2)


def clip_id_for(case_id, take, takes):
    if takes == 1:
        return case_id
    return case_id + "_take" + str(take)


def compare_key_for(compare_key, take, takes):
    if takes == 1:
        return compare_key
    return compare_key + "_take" + str(take)


def wav_path_for(clip_id):
    return OUTPUT_DIR / (clip_id + ".wav")


def settings_match(previous, case, take):
    """True when a saved clip used the same request settings."""
    if previous is None:
        return False
    return (
        previous.get("text") == case["text"]
        and previous.get("language_code") == case["language_code"]
        and previous.get("speaker") == case["speaker"]
        and previous.get("model") == MODEL
        and previous.get("take") == take
        and previous.get("status") == "ok"
    )


def should_skip(clip_id, case, take, previous_results, force, dummy):
    if force:
        return False
    wav_path = wav_path_for(clip_id)
    if not wav_path.exists():
        return False
    previous = previous_results.get(clip_id)
    if not settings_match(previous, case, take):
        return False
    # Dummy files should not skip a later real API run.
    if dummy:
        return previous.get("dummy") is True
    return previous.get("dummy") is not True


def check_text(text):
    """Return an error string if the text breaks the v4 Pro limits."""
    if len(text) > MAX_CHARS:
        return "Text is longer than 500 characters (tags included)."
    # Unknown tags are left for the API to warn about; length is the hard limit.
    return None


def write_dummy_wav(path, seconds=0.6, sample_rate=22050):
    """Write a short silent wav so the listening page can be checked offline."""
    n_frames = int(seconds * sample_rate)
    with wave.open(str(path), "w") as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(sample_rate)
        wav_file.writeframes(b"\x00\x00" * n_frames)


def decode_and_save_wav(response, path):
    """Decode response.audios[0] from base64 and save it as a wav file."""
    audio_b64 = response.audios[0]
    wav_bytes = base64.b64decode(audio_b64)
    with path.open("wb") as handle:
        handle.write(wav_bytes)


def header_value(headers, name):
    if not headers:
        return None
    lower_name = name.lower()
    for key, value in headers.items():
        if key.lower() == lower_name:
            return value
    return None


def wait_seconds_from_error(error, attempt):
    """Use Retry-After when present, otherwise wait a little longer each retry."""
    retry_after = header_value(getattr(error, "headers", None), "Retry-After")
    if retry_after:
        retry_after = retry_after.strip()
        if retry_after.isdigit():
            return max(1, int(retry_after))
        try:
            retry_at = parsedate_to_datetime(retry_after)
            delay = (retry_at - datetime.now(timezone.utc)).total_seconds()
            return max(1, int(delay))
        except (TypeError, ValueError, OverflowError):
            pass
    return 2 ** attempt


def status_code_of(error):
    return getattr(error, "status_code", None)


def error_message(error):
    status = status_code_of(error)
    body = getattr(error, "body", None)
    if status is None:
        return str(error)
    return "HTTP " + str(status) + ": " + str(body if body is not None else error)


def stop_message_for(status, error):
    if status in (401, 403):
        return (
            "Stopped early: the API key was rejected (HTTP "
            + str(status)
            + "). Check API_KEY in .env."
        )
    if status == 422:
        return (
            "Stopped early: HTTP 422. bulbul:v4-pro may not be enabled for this "
            "account, or the request was rejected. Details: " + error_message(error)
        )
    return "Stopped early: HTTP " + str(status)


def call_tts_with_retries(client, case):
    """Call the API. Retry 429/503/504 up to 3 times. Return (response, error)."""
    last_error = None
    # First try, then up to 3 retries.
    for attempt in range(1, MAX_RETRIES + 2):
        try:
            response = client.text_to_speech.convert(
                text=case["text"],
                language_code=case["language_code"],
                model=MODEL,
                speaker=case["speaker"],
            )
            return response, None
        except ApiError as error:
            last_error = error
            status = status_code_of(error)
            if status in STOP_STATUSES:
                return None, error
            if status in RETRY_STATUSES and attempt <= MAX_RETRIES:
                delay = wait_seconds_from_error(error, attempt)
                print(
                    "  Retryable HTTP "
                    + str(status)
                    + " on attempt "
                    + str(attempt)
                    + ". Waiting "
                    + str(delay)
                    + "s..."
                )
                time.sleep(delay)
                continue
            return None, error
        except Exception as error:
            return None, error
    return None, last_error


def make_result(clip_id, case, take, takes, status, request_id, warnings, error, dummy):
    return {
        "id": clip_id,
        "group": case["group"],
        "compare_key": compare_key_for(case["compare_key"], take, takes),
        "variant": case["variant"] if takes == 1 else case["variant"] + " (take " + str(take) + ")",
        "language_code": case["language_code"],
        "speaker": case["speaker"],
        "text": case["text"],
        "take": take,
        "model": MODEL,
        "status": status,
        "wav": clip_id + ".wav" if status in ("ok", "skipped") else None,
        "request_id": request_id,
        "warnings": warnings or [],
        "error": error,
        "dummy": dummy,
    }


def print_clip_log(clip_id, request_id, warnings, error):
    print("[" + clip_id + "]")
    print("  request_id: " + (request_id or "(none)"))
    if warnings:
        print("  warnings: " + "; ".join(str(item) for item in warnings))
    else:
        print("  warnings: (none)")
    if error:
        print("  error: " + error)


def generate_one(client, case, take, takes, dummy):
    """Generate one clip. Returns (result, stop_run_message_or_None)."""
    clip_id = clip_id_for(case["id"], take, takes)
    text_error = check_text(case["text"])
    if text_error:
        result = make_result(
            clip_id, case, take, takes, "error", None, [], text_error, dummy
        )
        print_clip_log(clip_id, None, [], text_error)
        return result, None

    wav_path = wav_path_for(clip_id)

    if dummy:
        write_dummy_wav(wav_path)
        request_id = "dummy-" + clip_id
        warnings = []
        result = make_result(
            clip_id, case, take, takes, "ok", request_id, warnings, None, True
        )
        print_clip_log(clip_id, request_id, warnings, None)
        return result, None

    response, error = call_tts_with_retries(client, case)
    if error is not None:
        status = status_code_of(error)
        message = error_message(error)
        result = make_result(
            clip_id, case, take, takes, "error", None, [], message, False
        )
        print_clip_log(clip_id, None, [], message)
        if status in STOP_STATUSES:
            return result, stop_message_for(status, error)
        return result, None

    request_id = response.request_id
    warnings = list(response.warnings or [])
    try:
        decode_and_save_wav(response, wav_path)
    except Exception as decode_error:
        message = "Could not save wav: " + str(decode_error)
        result = make_result(
            clip_id, case, take, takes, "error", request_id, warnings, message, False
        )
        print_clip_log(clip_id, request_id, warnings, message)
        return result, None

    result = make_result(
        clip_id, case, take, takes, "ok", request_id, warnings, None, False
    )
    print_clip_log(clip_id, request_id, warnings, None)
    return result, None


def selected_cases(only_group):
    if not only_group:
        return list(TEST_CASES)
    selected = []
    for case in TEST_CASES:
        if case["group"] == only_group:
            selected.append(case)
    return selected


def merge_results(previous_results, new_results):
    """Keep older clips that were not part of this run."""
    merged = dict(previous_results)
    for clip in new_results:
        merged[clip["id"]] = clip
    # Stable order: follow TEST_CASES, then any leftover ids.
    ordered = []
    seen = set()
    for case in TEST_CASES:
        # Include every take id that exists for this case.
        matching_ids = []
        for clip_id in merged:
            if clip_id == case["id"] or clip_id.startswith(case["id"] + "_take"):
                matching_ids.append(clip_id)
        matching_ids.sort()
        for clip_id in matching_ids:
            if clip_id not in seen:
                ordered.append(merged[clip_id])
                seen.add(clip_id)
    for clip_id, clip in merged.items():
        if clip_id not in seen:
            ordered.append(clip)
    return ordered


def print_summary(clips):
    print()
    print("Summary")
    print("-" * 88)
    header = (
        f"{'id':<36} {'language':<8} {'voice':<26} {'status':<8} warnings"
    )
    print(header)
    print("-" * 88)
    for clip in clips:
        warnings = clip.get("warnings") or []
        warning_text = "; ".join(str(item) for item in warnings) if warnings else "-"
        status = "skipped" if clip.get("run_status") == "skipped" else clip["status"]
        print(
            f"{clip['id']:<36} {clip['language_code']:<8} {clip['speaker']:<26} "
            f"{status:<8} {warning_text}"
        )
    print("-" * 88)
    skipped_count = sum(1 for clip in clips if clip.get("run_status") == "skipped")
    ok_count = sum(
        1
        for clip in clips
        if clip["status"] == "ok" and clip.get("run_status") != "skipped"
    )
    error_count = sum(1 for clip in clips if clip["status"] == "error")
    print(
        "ok: "
        + str(ok_count)
        + "    skipped: "
        + str(skipped_count)
        + "    errors: "
        + str(error_count)
    )


def write_report(clips):
    """Write outputs/report.html. Opens by double-click, no server needed."""
    page_clips = []
    for clip in clips:
        page_clips.append(
            {
                "id": clip["id"],
                "group": clip["group"],
                "group_title": GROUP_TITLES.get(clip["group"], clip["group"]),
                "compare_key": clip["compare_key"],
                "variant": clip["variant"],
                "language_code": clip["language_code"],
                "speaker": clip["speaker"],
                "text": clip["text"],
                "status": clip["status"],
                "wav": clip.get("wav"),
                "warnings": clip.get("warnings") or [],
                "error": clip.get("error"),
            }
        )

    clips_json = json.dumps(page_clips, ensure_ascii=False)
    clips_json = clips_json.replace("<", "\\u003c")
    html = REPORT_HTML.replace("/*CLIPS_JSON*/", clips_json)
    with REPORT_PATH.open("w", encoding="utf-8") as handle:
        handle.write(html)


REPORT_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Latest TTS model listening comparison</title>
  <style>
    :root {
      --bg: #f4f1ea;
      --card: #fffdf8;
      --ink: #1f1a17;
      --muted: #6b625b;
      --line: #e2d8cc;
      --accent: #b4532a;
      --ok: #2f6f4e;
      --bad: #9b2c2c;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: "Segoe UI", "Noto Sans", "Noto Sans Devanagari", "Noto Sans Gujarati", system-ui, sans-serif;
      background: var(--bg);
      color: var(--ink);
    }
    header, main { max-width: 1200px; margin: 0 auto; padding: 20px; }
    h1 { margin: 0 0 8px; font-size: 1.8rem; }
    h2 { margin: 28px 0 8px; }
    h3 { margin: 0 0 12px; font-size: 1.05rem; color: var(--muted); font-weight: normal; }
    p.lead { color: var(--muted); margin-top: 0; }
    .toolbar, .row, .clip {
      background: var(--card);
      border: 1px solid var(--line);
      border-radius: 12px;
    }
    .toolbar { padding: 16px; margin: 16px 0; }
    .toolbar { display: flex; flex-wrap: wrap; gap: 12px; align-items: end; }
    label { display: flex; flex-direction: column; gap: 4px; font-size: 0.9rem; }
    select, button {
      font: inherit;
      padding: 6px 8px;
    }
    button {
      background: var(--accent);
      color: white;
      border: 0;
      border-radius: 8px;
      cursor: pointer;
      padding: 8px 12px;
    }
    button.secondary { background: #3f3a36; }
    .row { padding: 16px; margin: 12px 0 20px; }
    .row-head { display: flex; justify-content: space-between; gap: 12px; align-items: center; flex-wrap: wrap; }
    .cards {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));
      gap: 12px;
    }
    .clip { padding: 12px; }
    .clip h4 { margin: 0 0 6px; }
    .meta, .tiny { color: var(--muted); font-size: 0.9rem; }
    .text {
      white-space: pre-wrap;
      background: #f7f1e8;
      padding: 8px;
      border-radius: 8px;
      margin: 8px 0;
    }
    audio { width: 100%; margin: 8px 0; }
    .warn { color: #8a5a00; }
    .error { color: var(--bad); }
    .ok { color: var(--ok); }
    .hidden { display: none; }
    @media (max-width: 720px) {
      .cards { grid-template-columns: 1fr; }
    }
  </style>
</head>
<body>
  <header>
    <h1>Latest TTS model listening comparison</h1>
    <p class="lead">Play clips side by side and compare the variants in each row.</p>
    <div class="toolbar">
      <label>Language
        <select id="filter-language">
          <option value="">All languages</option>
          <option value="en-IN">English (en-IN)</option>
          <option value="hi-IN">Hindi (hi-IN)</option>
          <option value="gu-IN">Gujarati (gu-IN)</option>
        </select>
      </label>
      <label>Group
        <select id="filter-group">
          <option value="">All groups</option>
          <option value="A">A — Emotions</option>
          <option value="B">B — Sound tags</option>
          <option value="C">C — Emotional words</option>
          <option value="D">D — Voices</option>
          <option value="E">E — Writing style</option>
        </select>
      </label>
    </div>
  </header>
  <main id="app"></main>
  <script>
    const CLIPS = /*CLIPS_JSON*/;

    function pauseOthers(current) {
      document.querySelectorAll("audio").forEach(function (audio) {
        if (audio !== current) {
          audio.pause();
        }
      });
    }

    function applyFilters() {
      const language = document.getElementById("filter-language").value;
      const group = document.getElementById("filter-group").value;
      document.querySelectorAll(".group-block").forEach(function (block) {
        const groupMatch = !group || block.dataset.group === group;
        let visibleRows = 0;
        block.querySelectorAll(".row").forEach(function (row) {
          const languageMatch = !language || row.dataset.language === language;
          const show = groupMatch && languageMatch;
          row.classList.toggle("hidden", !show);
          if (show) visibleRows += 1;
        });
        block.classList.toggle("hidden", visibleRows === 0);
      });
    }

    function playRow(row) {
      const audios = Array.from(row.querySelectorAll("audio"));
      if (!audios.length) return;
      let index = 0;
      function playNext() {
        if (index >= audios.length) return;
        const audio = audios[index];
        index += 1;
        pauseOthers(audio);
        audio.currentTime = 0;
        const playPromise = audio.play();
        audio.onended = playNext;
        if (playPromise) {
          playPromise.catch(function () { playNext(); });
        }
      }
      playNext();
    }

    function render() {
      const app = document.getElementById("app");
      app.innerHTML = "";

      const groups = [];
      CLIPS.forEach(function (clip) {
        if (groups.indexOf(clip.group) === -1) groups.push(clip.group);
      });

      groups.forEach(function (group) {
        const groupClips = CLIPS.filter(function (clip) { return clip.group === group; });
        const block = document.createElement("section");
        block.className = "group-block";
        block.dataset.group = group;
        const title = document.createElement("h2");
        title.textContent = "Group " + group + ": " + (groupClips[0] ? groupClips[0].group_title : group);
        block.appendChild(title);

        const compareKeys = [];
        groupClips.forEach(function (clip) {
          if (compareKeys.indexOf(clip.compare_key) === -1) compareKeys.push(clip.compare_key);
        });

        compareKeys.forEach(function (compareKey) {
          const rowClips = groupClips.filter(function (clip) { return clip.compare_key === compareKey; });
          const row = document.createElement("div");
          row.className = "row";
          row.dataset.language = rowClips[0] ? rowClips[0].language_code : "";
          row.dataset.compareKey = compareKey;

          const head = document.createElement("div");
          head.className = "row-head";
          const heading = document.createElement("h3");
          heading.textContent = compareKey;
          const playAll = document.createElement("button");
          playAll.type = "button";
          playAll.className = "secondary";
          playAll.textContent = "Play all in this row";
          playAll.addEventListener("click", function () { playRow(row); });
          head.appendChild(heading);
          head.appendChild(playAll);
          row.appendChild(head);

          const cards = document.createElement("div");
          cards.className = "cards";

          rowClips.forEach(function (clip) {
            const card = document.createElement("article");
            card.className = "clip";

            const variant = document.createElement("h4");
            variant.textContent = clip.variant;
            card.appendChild(variant);

            const meta = document.createElement("div");
            meta.className = "meta";
            meta.textContent = clip.language_code + " · " + clip.speaker;
            card.appendChild(meta);

            const text = document.createElement("div");
            text.className = "text";
            text.textContent = clip.text;
            card.appendChild(text);

            if (clip.status === "error" || !clip.wav) {
              const error = document.createElement("p");
              error.className = "error";
              error.textContent = clip.error || "This clip failed.";
              card.appendChild(error);
            } else {
              const audio = document.createElement("audio");
              audio.controls = true;
              audio.preload = "none";
              audio.src = clip.wav;
              audio.addEventListener("play", function () { pauseOthers(audio); });
              card.appendChild(audio);
            }

            const warnings = document.createElement("p");
            warnings.className = clip.warnings && clip.warnings.length ? "warn tiny" : "tiny";
            warnings.textContent = "warnings: " + ((clip.warnings && clip.warnings.length) ? clip.warnings.join("; ") : "none");
            card.appendChild(warnings);

            cards.appendChild(card);
          });

          row.appendChild(cards);
          block.appendChild(row);
        });

        app.appendChild(block);
      });

      applyFilters();
    }

    document.getElementById("filter-language").addEventListener("change", applyFilters);
    document.getElementById("filter-group").addEventListener("change", applyFilters);
    render();
  </script>
</body>
</html>
"""


def main():
    args = parse_args()
    OUTPUT_DIR.mkdir(exist_ok=True)

    client = None
    if not args.dummy:
        load_dotenv()
        api_key = os.environ.get("API_KEY")
        if not api_key:
            print("Missing API_KEY in .env")
            sys.exit(1)
        client = SarvamAI(api_subscription_key=api_key, timeout=90)

    previous_results = load_previous_results()
    cases = selected_cases(args.only)
    new_results = []
    generated = 0
    stop_message = None

    print("Model: " + MODEL)
    print("Clips selected: " + str(len(cases) * args.takes))
    if args.dummy:
        print("Dummy mode: writing silent wav files, no API calls.")

    for case in cases:
        for take in range(1, args.takes + 1):
            if args.limit is not None and generated >= args.limit:
                break
            clip_id = clip_id_for(case["id"], take, args.takes)
            generated += 1

            if should_skip(clip_id, case, take, previous_results, args.force, args.dummy):
                previous = previous_results[clip_id]
                skipped = dict(previous)
                skipped["status"] = "ok"
                skipped["run_status"] = "skipped"
                new_results.append(skipped)
                print("[" + clip_id + "] skipped (already generated)")
                print("  request_id: " + str(previous.get("request_id") or "(none)"))
                warnings = previous.get("warnings") or []
                print(
                    "  warnings: "
                    + ("; ".join(str(item) for item in warnings) if warnings else "(none)")
                )
                continue

            result, stop_message = generate_one(
                client, case, take, args.takes, args.dummy
            )
            new_results.append(result)
            if stop_message:
                break
        if stop_message or (args.limit is not None and generated >= args.limit):
            break

    merged = merge_results(previous_results, new_results)
    save_results(merged, args.dummy)
    write_report(merged)
    print_summary(new_results)
    print()
    print("Wrote " + str(RESULTS_PATH))
    print("Open " + str(REPORT_PATH) + " in a browser to listen.")

    if stop_message:
        print()
        print(stop_message)
        sys.exit(1)


if __name__ == "__main__":
    main()
