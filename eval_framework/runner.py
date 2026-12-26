"""Run evaluation cases against Sarvam TTS and write structured outputs.

Failures are isolated: one bad clip is recorded and the run continues.
429/503/504 are retried. 401/403/422 stop the run because later calls would
fail for the same account or model-access reason.
"""

import base64
import csv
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

from eval_framework.config import (
    CSV_COLUMNS,
    MAX_CHARS,
    MAX_RETRIES,
    MODEL,
    RETRY_STATUSES,
    STOP_STATUSES,
    TIMEOUT_SECONDS,
)

OUTPUT_DIR = Path("eval_outputs")
AUDIO_DIR = OUTPUT_DIR / "audio"
CSV_PATH = OUTPUT_DIR / "results.csv"
JSON_PATH = OUTPUT_DIR / "results.json"


def load_api_key():
    """Read the key from the environment. Never write it to results."""
    load_dotenv()
    return os.environ.get("SARVAM_API_KEY") or os.environ.get("API_KEY")


def clip_id(test_id, take, takes):
    if takes == 1:
        return test_id
    return test_id + "_take" + str(take)


def audio_path_for(clip_name):
    return AUDIO_DIR / (clip_name + ".wav")


def write_dummy_wav(path, seconds=0.5, sample_rate=22050):
    n_frames = int(seconds * sample_rate)
    with wave.open(str(path), "w") as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(sample_rate)
        wav_file.writeframes(b"\x00\x00" * n_frames)


def decode_and_save(response, path):
    wav_bytes = base64.b64decode(response.audios[0])
    with path.open("wb") as handle:
        handle.write(wav_bytes)


def header_value(headers, name):
    if not headers:
        return None
    for key, value in headers.items():
        if key.lower() == name.lower():
            return value
    return None


def retry_delay(error, attempt):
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


def error_text(error):
    status = getattr(error, "status_code", None)
    body = getattr(error, "body", None)
    if status is None:
        return str(error)
    return "HTTP " + str(status) + ": " + str(body if body is not None else error)


def call_with_retries(client, case):
    last_error = None
    for attempt in range(1, MAX_RETRIES + 2):
        try:
            response = client.text_to_speech.convert(
                text=case["input_text"],
                language_code=case["language"],
                model=MODEL,
                speaker=case["voice"],
            )
            return response, None
        except ApiError as error:
            last_error = error
            status = getattr(error, "status_code", None)
            if status in STOP_STATUSES:
                return None, error
            if status in RETRY_STATUSES and attempt <= MAX_RETRIES:
                delay = retry_delay(error, attempt)
                print(
                    "  retry HTTP "
                    + str(status)
                    + ", waiting "
                    + str(delay)
                    + "s"
                )
                time.sleep(delay)
                continue
            return None, error
        except Exception as error:
            return None, error
    return None, last_error


def make_row(case, clip_name, take, status, audio_path, warnings, request_id, error):
    return {
        "dimension": case["dimension"],
        "test_id": clip_name,
        "input_text": case["input_text"],
        "emotion": case["emotion"],
        "sound_tag": case["sound_tag"],
        "language": case["language"],
        "voice": case["voice"],
        "audio_path": audio_path or "",
        "warnings": " | ".join(warnings) if warnings else "",
        "notes": case["notes"],
        "take": take,
        "status": status,
        "request_id": request_id or "",
        "error": error or "",
    }


def load_previous_rows():
    if not JSON_PATH.exists():
        return {}
    with JSON_PATH.open(encoding="utf-8") as handle:
        data = json.load(handle)
    previous = {}
    for row in data.get("results", []):
        previous[row["test_id"]] = row
    return previous


def save_outputs(rows):
    OUTPUT_DIR.mkdir(exist_ok=True)
    payload = {
        "model": MODEL,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "results": rows,
    }
    with JSON_PATH.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2)

    with CSV_PATH.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=CSV_COLUMNS)
        writer.writeheader()
        for row in rows:
            writer.writerow({column: row.get(column, "") for column in CSV_COLUMNS})


def already_done(previous, clip_name, case, force, dummy):
    if force:
        return False
    path = audio_path_for(clip_name)
    row = previous.get(clip_name)
    if row is None or not path.exists():
        return False
    if row.get("status") != "ok":
        return False
    if row.get("input_text") != case["input_text"]:
        return False
    if row.get("voice") != case["voice"] or row.get("language") != case["language"]:
        return False
    # Dummy files must not skip a later real API run.
    was_dummy = str(row.get("request_id", "")).startswith("dummy-")
    if dummy:
        return was_dummy
    return not was_dummy


def selected_cases(all_cases, dimension, only_critical):
    selected = []
    for case in all_cases:
        if dimension and not case["dimension"].startswith(dimension):
            continue
        if only_critical and not case["critical"]:
            continue
        selected.append(case)
    return selected


def takes_for(case, takes, critical_takes):
    if case["critical"]:
        return max(takes, critical_takes)
    return takes


def print_summary(rows):
    print()
    print("Summary")
    print("-" * 96)
    print(f"{'test_id':<36} {'lang':<8} {'voice':<26} {'status':<8} warnings")
    print("-" * 96)
    for row in rows:
        warning = row["warnings"] or "-"
        print(
            f"{row['test_id']:<36} {row['language']:<8} {row['voice']:<26} "
            f"{row['status']:<8} {warning}"
        )
    print("-" * 96)
    ok_count = sum(1 for row in rows if row["status"] == "ok")
    skip_count = sum(1 for row in rows if row["status"] == "skipped")
    error_count = sum(1 for row in rows if row["status"] == "error")
    print(
        "ok: "
        + str(ok_count)
        + "    skipped: "
        + str(skip_count)
        + "    failed: "
        + str(error_count)
    )


def run(cases, takes, critical_takes, limit, force, dummy):
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    previous = load_previous_rows()
    client = None
    if not dummy:
        api_key = load_api_key()
        if not api_key:
            print("Missing SARVAM_API_KEY (or API_KEY) in the environment or .env")
            sys.exit(1)
        client = SarvamAI(api_subscription_key=api_key, timeout=TIMEOUT_SECONDS)

    rows = []
    generated = 0
    stop_message = None

    for case in cases:
        case_takes = takes_for(case, takes, critical_takes)
        for take in range(1, case_takes + 1):
            if limit is not None and generated >= limit:
                break
            generated += 1
            clip_name = clip_id(case["test_id"], take, case_takes)
            wav_path = audio_path_for(clip_name)

            if len(case["input_text"]) > MAX_CHARS:
                row = make_row(
                    case,
                    clip_name,
                    take,
                    "error",
                    "",
                    [],
                    "",
                    "Text exceeds 500 characters, tags included.",
                )
                rows.append(row)
                print("[" + clip_name + "] error: text too long")
                continue

            if already_done(previous, clip_name, case, force, dummy):
                old = dict(previous[clip_name])
                old["status"] = "skipped"
                rows.append(old)
                print("[" + clip_name + "] skipped")
                print("  request_id: " + (old.get("request_id") or "(none)"))
                print("  warnings: " + (old.get("warnings") or "(none)"))
                continue

            print("[" + clip_name + "]")
            if dummy:
                write_dummy_wav(wav_path)
                request_id = "dummy-" + clip_name
                row = make_row(
                    case,
                    clip_name,
                    take,
                    "ok",
                    str(wav_path),
                    [],
                    request_id,
                    "",
                )
                rows.append(row)
                print("  request_id: " + request_id)
                print("  warnings: (none)")
                continue

            response, error = call_with_retries(client, case)
            if error is not None:
                status = getattr(error, "status_code", None)
                message = error_text(error)
                row = make_row(case, clip_name, take, "error", "", [], "", message)
                rows.append(row)
                print("  request_id: (none)")
                print("  warnings: (none)")
                print("  error: " + message)
                if status in STOP_STATUSES:
                    if status in (401, 403):
                        stop_message = (
                            "Stopped early: API key rejected. Check SARVAM_API_KEY."
                        )
                    else:
                        stop_message = (
                            "Stopped early: HTTP 422. bulbul:v4-pro may not be "
                            "enabled for this account."
                        )
                    break
                continue

            request_id = response.request_id or ""
            warnings = list(response.warnings or [])
            try:
                decode_and_save(response, wav_path)
            except Exception as decode_error:
                message = "Could not save wav: " + str(decode_error)
                row = make_row(
                    case,
                    clip_name,
                    take,
                    "error",
                    "",
                    warnings,
                    request_id,
                    message,
                )
                rows.append(row)
                print("  request_id: " + (request_id or "(none)"))
                print("  warnings: " + (" | ".join(warnings) if warnings else "(none)"))
                print("  error: " + message)
                continue

            row = make_row(
                case,
                clip_name,
                take,
                "ok",
                str(wav_path),
                warnings,
                request_id,
                "",
            )
            rows.append(row)
            print("  request_id: " + (request_id or "(none)"))
            print("  warnings: " + (" | ".join(warnings) if warnings else "(none)"))

        if stop_message or (limit is not None and generated >= limit):
            break

    # Keep older successful rows that were not part of this run.
    merged = dict(previous)
    for row in rows:
        stored = dict(row)
        if stored["status"] == "skipped":
            stored["status"] = "ok"
        merged[stored["test_id"]] = stored
    ordered = [merged[key] for key in sorted(merged)]
    save_outputs(ordered)
    print_summary(rows)
    print()
    print("Wrote " + str(CSV_PATH))
    print("Wrote " + str(JSON_PATH))
    print("Audio files are in " + str(AUDIO_DIR))
    if stop_message:
        print()
        print(stop_message)
        return 1
    return 0
