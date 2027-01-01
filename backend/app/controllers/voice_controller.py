"""Runs the pipeline and reports each stage as it starts."""
from collections.abc import Iterator

import numpy as np

from app.core.errors import AppError, error_body, log_exception
from app.core.privacy import mask_aadhaar
from app.schemas.voice import VoiceResult
from app.services.extraction_service import ExtractionService
from app.services.speech_service import SpeechService
from app.services.translation_service import TranslationService

LANGUAGE_NAMES = {"kn": "Kannada", "te": "Telugu", "ta": "Tamil", "ml": "Malayalam"}


class VoiceController:
    def __init__(self, speech: SpeechService, translation: TranslationService, extraction: ExtractionService):
        self.speech, self.translation, self.extraction = speech, translation, extraction

    def ensure_ready(self) -> None:
        self.speech.ensure_ready()
        self.translation.ensure_ready()

    def run(self, audio: np.ndarray, language: str) -> Iterator[dict]:
        yield {"event": "stage", "stage": "transcribing"}
        transcript = self.speech.transcribe(audio, language)
        warnings = []
        if transcript.detected_language != language and transcript.detected_probability >= 0.6:
            name = LANGUAGE_NAMES.get(transcript.detected_language, transcript.detected_language)
            warnings.append(f"The speech sounds like {name}, but {LANGUAGE_NAMES[language]} is selected.")
        spoken = mask_aadhaar(transcript.text)
        yield {"event": "transcription", "text": spoken}

        yield {"event": "stage", "stage": "translating"}
        english = self.translation.translate(transcript.text, language)
        english = mask_aadhaar(english)
        yield {"event": "translation", "text": english}

        yield {"event": "stage", "stage": "extracting"}
        result = VoiceResult(
            selected_language=language,
            detected_language=transcript.detected_language,
            detected_language_probability=transcript.detected_probability,
            transcription=spoken,
            translation=english,
            fields=self.extraction.extract(english, transcript.text),
            warnings=warnings,
        )
        yield {"event": "result", "data": result.model_dump()}

    def process(self, audio: np.ndarray, language: str) -> dict:
        try:
            *_, last = self.run(audio, language)
        except AppError:
            raise
        except Exception as exc:
            log_exception("voice pipeline", exc)
            raise AppError(500, "processing_failed", "Audio processing failed. Please try again.") from exc
        return last["data"]

    def stream(self, audio: np.ndarray, language: str) -> Iterator[dict]:
        """Like run(), but failures become a final error event (HTTP status is already sent)."""
        try:
            yield from self.run(audio, language)
        except AppError as exc:
            yield {"event": "error", **error_body(exc.code, exc.message)}
        except Exception as exc:
            log_exception("voice pipeline", exc)
            yield {"event": "error", **error_body("processing_failed", "Audio processing failed. Please try again.")}
