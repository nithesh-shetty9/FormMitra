"""Speech to text. Replace FasterWhisperSpeechService to change the model."""
import importlib.util
import logging
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

import numpy as np

from app.core.errors import AppError, ModelNotReadyError

logger = logging.getLogger("formfiller.models.speech")


@dataclass
class Transcription:
    text: str
    detected_language: str
    detected_probability: float


class SpeechService(Protocol):
    def ensure_ready(self) -> None: ...
    def transcribe(self, audio: np.ndarray, language: str) -> Transcription: ...


class FasterWhisperSpeechService:
    def __init__(self, model_dir: Path, device: str = "auto", compute_type: str = "default"):
        self.model_dir, self.device, self.compute_type = model_dir, device, compute_type
        self._model = None
        self._lock = threading.Lock()

    def ensure_ready(self) -> None:
        if self._model is not None:
            return
        if importlib.util.find_spec("faster_whisper") is None:
            raise ModelNotReadyError("Speech recognition is not installed. Run: pip install -r requirements-ml.txt")
        if not (self.model_dir / "model.bin").is_file():
            raise ModelNotReadyError(
                f"Speech model not found in '{self.model_dir.name}'. Run: python scripts/download_models.py"
            )

    def _load(self):
        if self._model is None:
            self.ensure_ready()
            from faster_whisper import WhisperModel

            try:
                logger.info("Loading speech model from %s on %s", self.model_dir.name, self.device)
                self._model = WhisperModel(
                    str(self.model_dir), device=self.device,
                    compute_type=self.compute_type, local_files_only=True,
                )
            except Exception as exc:
                logger.error("Speech model load failed: %s", type(exc).__name__)
                raise ModelNotReadyError("The speech model failed to load. Check device and memory settings.") from exc
            logger.info("Speech model loaded")
        return self._model

    def transcribe(self, audio: np.ndarray, language: str) -> Transcription:
        with self._lock:
            model = self._load()
            detected, probability, _ = model.detect_language(audio)
            # Transcribe in the language the user chose; detection is only advisory.
            segments, _ = model.transcribe(
                audio, language=language, task="transcribe",
                vad_filter=True, condition_on_previous_text=False,
            )
            text = " ".join(s.text.strip() for s in segments).strip()  # generator runs here
        if not text:
            raise AppError(422, "no_speech", "No speech was recognised. Please speak clearly and try again.")
        return Transcription(text, detected, float(probability))
