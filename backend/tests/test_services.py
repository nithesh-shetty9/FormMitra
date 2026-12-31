from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from app.core.config import BACKEND_DIR
from app.core.errors import AppError, ModelNotReadyError
from app.services.speech_service import FasterWhisperSpeechService
from app.services.translation_service import IndicTrans2TranslationService, split_sentences

AUDIO = np.zeros(16000, np.float32)


def speech_with(segments, detected="ta"):
    calls = {}

    def transcribe(audio, **kwargs):
        calls.update(kwargs)
        return iter(SimpleNamespace(text=s) for s in segments), None

    service = FasterWhisperSpeechService(Path("unused"))
    service._model = SimpleNamespace(detect_language=lambda a: (detected, 0.8, []), transcribe=transcribe)
    return service, calls


def test_speech_uses_selected_language_and_reports_detected():
    service, calls = speech_with([" one ", "two"])
    result = service.transcribe(AUDIO, "kn")
    assert (result.text, result.detected_language, calls["language"], calls["task"]) == ("one two", "ta", "kn", "transcribe")


def test_speech_with_no_words_is_an_error():
    service, _ = speech_with([])
    with pytest.raises(AppError) as error:
        service.transcribe(AUDIO, "kn")
    assert error.value.code == "no_speech"


def test_missing_model_files(tmp_path):
    with pytest.raises(ModelNotReadyError):
        FasterWhisperSpeechService(tmp_path).ensure_ready()
    with pytest.raises(ModelNotReadyError):
        IndicTrans2TranslationService(tmp_path).ensure_ready()


def test_split_sentences_keeps_emails_and_decimals():
    assert split_sentences("Mail a.b@x.com now. Pay 2.5 only।  Ok?") == ["Mail a.b@x.com now.", "Pay 2.5 only।", "Ok?"]


class Inputs(dict):
    def to(self, device):
        return self


def test_translation_flow_with_real_preprocessor_and_stub_model():
    """Checks batching and language tags. The model and tokenizer are stubs."""
    torch = pytest.importorskip("torch")
    processor = pytest.importorskip("IndicTransToolkit.processor").IndicProcessor(inference=True)
    seen = []

    def tokenizer(batch, **kwargs):
        seen.extend(batch)
        return Inputs(n=len(batch))

    tokenizer.batch_decode = lambda tokens, **kwargs: ["Hello."] * tokens
    model = SimpleNamespace(generate=lambda n, **kwargs: n)
    service = IndicTrans2TranslationService(Path("unused"))
    service._bundle = (torch, tokenizer, model, processor, "cpu")
    assert service.translate("ಒಂದು. " * 6, "kn") == " ".join(["Hello."] * 6)
    assert len(seen) == 6 and all(s.startswith("kan_Knda eng_Latn") for s in seen)


@pytest.mark.models
@pytest.mark.parametrize("language", ["kn", "te", "ta", "ml"])
def test_real_translation_model(language):
    import json
    service = IndicTrans2TranslationService(BACKEND_DIR / "models_store" / "indictrans2-indic-en-dist-200M")
    try:
        service.ensure_ready()
    except ModelNotReadyError as exc:
        pytest.skip(exc.message)
    examples = json.loads(
        (BACKEND_DIR.parent / "examples" / "language_examples.json").read_text(encoding="utf-8")
    )["examples"]
    example = next(e for e in examples if e["language"] == language)
    english = service.translate(example["speech"], language)
    for field in ("phone_number", "pin_code"):
        if field in example["expected"]:
            assert example["expected"][field] in english.replace(" ", "")


@pytest.mark.models
@pytest.mark.parametrize("language", ["kn", "te", "ta", "ml"])
def test_real_speech_model(language):
    """Put your own recordings in tests/audio/<code>.wav to run this."""
    from app.services.audio_service import load_audio
    clip = BACKEND_DIR / "tests" / "audio" / f"{language}.wav"
    service = FasterWhisperSpeechService(BACKEND_DIR / "models_store" / "faster-whisper-large-v3")
    try:
        service.ensure_ready()
    except ModelNotReadyError as exc:
        pytest.skip(exc.message)
    if not clip.exists():
        pytest.skip(f"No recording at {clip.name}")
    assert service.transcribe(load_audio(clip.read_bytes(), "audio/wav", 10**7, 120), language).text
