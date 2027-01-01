#!/usr/bin/env python3
"""Score the pipeline against consented, human-verified voice answers.

  python scripts/evaluate.py ../evaluation/data/manifest.jsonl

Runs the real speech and translation models. See evaluation/README.md.
"""
import argparse
import json
import re
import sys
import time
import unicodedata
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.schemas.voice import FIELD_NAMES  # noqa: E402

REQUIRED_SAMPLES = 50
CONTENT_TYPES = {".wav": "audio/wav", ".ogg": "audio/ogg", ".webm": "audio/webm", ".m4a": "audio/mp4",
                 ".mp3": "audio/mpeg"}
PRESERVED = {"name": ("full_name",), "number": ("phone_number", "pin_code", "land_area_acres", "survey_number"),
             "date": ("date_of_birth",)}


def words(text: str) -> list[str]:
    text = unicodedata.normalize("NFC", text).lower().replace("\u200c", "").replace("\u200d", "")
    # Strip punctuation by Unicode category: \w would split Indic vowel signs off their words.
    return "".join(" " if unicodedata.category(c)[0] in "PS" else c for c in text).split()


def edit_distance(reference: list, hypothesis: list) -> int:
    row = list(range(len(hypothesis) + 1))
    for i, expected in enumerate(reference, 1):
        diagonal, row[0] = row[0], i
        for j, actual in enumerate(hypothesis, 1):
            diagonal, row[j] = row[j], min(row[j] + 1, row[j - 1] + 1, diagonal + (expected != actual))
    return row[-1]


def char_f2(reference: str, hypothesis: str, n: int = 6) -> float:
    """Character n-gram F2, a simple chrF-style translation score from 0 to 1."""
    reference, hypothesis = " ".join(words(reference)), " ".join(words(hypothesis))
    scores = []
    for size in range(1, n + 1):
        a = Counter(reference[i:i + size] for i in range(len(reference) - size + 1))
        b = Counter(hypothesis[i:i + size] for i in range(len(hypothesis) - size + 1))
        if not a or not b:
            continue
        overlap = sum((a & b).values())
        precision, recall = overlap / sum(b.values()), overlap / sum(a.values())
        scores.append(5 * precision * recall / (4 * precision + recall) if overlap else 0.0)
    return sum(scores) / len(scores) if scores else 0.0


def same_value(expected: str, actual: str) -> bool:
    return " ".join(str(expected).split()).casefold() == " ".join(str(actual).split()).casefold()


def load_manifest(path: Path) -> list[dict]:
    """Read and check every sample. Any problem stops the run."""
    samples, problems, seen = [], [], set()
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        item = json.loads(line)
        label = f"line {number}"
        for key in ("id", "audio", "transcription", "translation", "verified_by"):
            if not str(item.get(key, "")).strip():
                problems.append(f"{label}: '{key}' is missing")
        consent = item.get("consent") or {}
        if consent.get("given") is not True or not consent.get("date"):
            problems.append(f"{label}: consent.given must be true and consent.date set")
        expected = item.get("fields")
        if not isinstance(expected, dict) or set(expected) - set(FIELD_NAMES):
            problems.append(f"{label}: 'fields' must use only: {', '.join(FIELD_NAMES)}")
        audio = path.parent / str(item.get("audio", ""))
        if not audio.is_file():
            problems.append(f"{label}: recording not found")
        for value in (item.get("id"), audio.resolve()):
            if value in seen:
                problems.append(f"{label}: duplicate id or recording")
            seen.add(value)
        samples.append(item | {"audio_path": audio})
    if problems:
        raise ValueError("\n".join(problems))
    return samples


def score(samples: list[dict], outputs: list[dict]) -> dict:
    """outputs[i] holds transcription, translation, fields {name: value} and seconds."""
    errors = total_words = correct = expected_total = invented = 0
    quality = []
    groups = {name: [0, 0] for name in PRESERVED}
    for sample, output in zip(samples, outputs, strict=True):
        reference = words(sample["transcription"])
        errors += edit_distance(reference, words(output["transcription"]))
        total_words += len(reference)
        quality.append(char_f2(sample["translation"], output["translation"]))
        for name in FIELD_NAMES:
            expected, actual = sample["fields"].get(name, ""), output["fields"].get(name, "")
            if not str(expected).strip():
                invented += bool(str(actual).strip())
                continue
            match = same_value(expected, actual)
            expected_total += 1
            correct += match
            for group, names in PRESERVED.items():
                if name in names:
                    groups[group][0] += match
                    groups[group][1] += 1

    def ratio(part, whole):
        return round(part / whole, 4) if whole else None

    return {
        "samples": len(samples),
        "complete": len(samples) >= REQUIRED_SAMPLES,
        "word_error_rate": ratio(errors, total_words),
        "translation_char_f2": ratio(sum(quality), len(quality)),
        "field_accuracy": ratio(correct, expected_total),
        "fields_invented": invented,
        **{f"{group}_accuracy": ratio(*counts) for group, counts in groups.items()},
        "mean_seconds": ratio(sum(o["seconds"] for o in outputs), len(outputs)),
    }


def run_models(samples: list[dict]) -> list[dict]:
    from app.core.config import get_settings
    from app.services.audio_service import load_audio
    from app.services.extraction_service import ExtractionService
    from app.services.speech_service import FasterWhisperSpeechService
    from app.services.translation_service import IndicTrans2TranslationService

    settings = get_settings()
    speech = FasterWhisperSpeechService(settings.model_path(settings.whisper_model_dir),
                                        settings.whisper_device, settings.whisper_compute_type)
    translation = IndicTrans2TranslationService(settings.model_path(settings.translation_model_dir),
                                                settings.translation_device)
    speech.ensure_ready()
    translation.ensure_ready()
    outputs = []
    for sample in samples:
        language = sample.get("language", "kn")
        start = time.perf_counter()
        data = sample["audio_path"].read_bytes()
        content_type = CONTENT_TYPES.get(sample["audio_path"].suffix.lower(), "")
        audio = load_audio(data, content_type, settings.max_audio_bytes, settings.max_audio_seconds)
        text = speech.transcribe(audio, language).text
        english = translation.translate(text, language)
        fields = ExtractionService().extract(english, text).model_dump()
        outputs.append({"transcription": text, "translation": english,
                        "fields": {k: v["value"] for k, v in fields.items()},
                        "seconds": time.perf_counter() - start})
    return outputs


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    args = parser.parse_args()
    if not args.manifest.is_file():
        print("BLOCKED: no dataset manifest found.", file=sys.stderr)
        return 2
    try:
        samples = load_manifest(args.manifest)
    except ValueError as exc:
        print(f"Invalid dataset:\n{exc}", file=sys.stderr)
        return 1
    if not samples:
        print("BLOCKED: the dataset is empty.", file=sys.stderr)
        return 2
    report = score(samples, run_models(samples))
    print(json.dumps(report, indent=2))
    # Fewer than 50 answers is useful for debugging but does not meet the requirement.
    return 0 if report["complete"] else 3


if __name__ == "__main__":
    raise SystemExit(main())
