"""Checks the scoring code with tiny hand-made values. This is not an accuracy result."""
import json

import pytest

from scripts.evaluate import char_f2, edit_distance, load_manifest, score, words


def test_indic_words_keep_vowel_signs():
    assert words("ನನ್ನ ಹೆಸರು, ರವಿ.") == ["ನನ್ನ", "ಹೆಸರು", "ರವಿ"]


def test_metrics():
    assert edit_distance(["a", "b", "c"], ["a", "x", "c", "d"]) == 2
    assert char_f2("same text", "same text") == 1.0
    assert char_f2("abc", "xyz") == 0.0


def test_score_counts_wrong_missing_and_invented_fields():
    sample = {"transcription": "one two", "translation": "one two",
              "fields": {"full_name": "Ravi", "land_area_acres": "2.5"}}
    output = {"transcription": "one too", "translation": "one two", "seconds": 1.0,
              "fields": {"full_name": "ravi", "land_area_acres": "2", "crop": "Paddy"}}
    report = score([sample], [output])
    assert report["word_error_rate"] == 0.5 and report["field_accuracy"] == 0.5
    assert (report["fields_invented"], report["name_accuracy"], report["number_accuracy"]) == (1, 1.0, 0.0)
    assert report["date_accuracy"] is None and report["complete"] is False


def test_manifest_requires_consent_and_recording(tmp_path):
    manifest = tmp_path / "manifest.jsonl"
    manifest.write_text(json.dumps({"id": "1", "audio": "missing.wav", "transcription": "x",
                                    "translation": "x", "verified_by": "x", "fields": {}}))
    with pytest.raises(ValueError, match="consent") as error:
        load_manifest(manifest)
    assert "recording not found" in str(error.value)
