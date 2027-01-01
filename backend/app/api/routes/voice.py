import json
from functools import lru_cache
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile
from fastapi.responses import StreamingResponse

from app.api.auth import current_user
from app.controllers.voice_controller import VoiceController
from app.core.config import Settings, get_settings
from app.schemas.submission import Language
from app.schemas.voice import VoiceResult
from app.services.audio_service import load_audio
from app.services.extraction_service import ExtractionService
from app.services.speech_service import FasterWhisperSpeechService
from app.services.translation_service import IndicTrans2TranslationService

router = APIRouter(prefix="/api/v1/voice", tags=["voice"])


@lru_cache
def get_voice_controller() -> VoiceController:
    """Swap models here; the rest of the app depends only on the service interfaces."""
    s = get_settings()
    return VoiceController(
        FasterWhisperSpeechService(s.model_path(s.whisper_model_dir), s.whisper_device, s.whisper_compute_type),
        IndicTrans2TranslationService(s.model_path(s.translation_model_dir), s.translation_device),
        ExtractionService(),
    )


@router.post("/process", response_model=VoiceResult, dependencies=[Depends(current_user)])
def process_voice(
    audio: Annotated[UploadFile, File()],
    language: Annotated[Language, Form()],
    form_type: Annotated[Literal["personal_information"], Form()] = "personal_information",
    stream: Annotated[bool, Query(description="Return newline-delimited JSON progress events")] = False,
    settings: Settings = Depends(get_settings),
    controller: VoiceController = Depends(get_voice_controller),
):
    try:
        data = audio.file.read(settings.max_audio_bytes + 1)
        samples = load_audio(data, audio.content_type, settings.max_audio_bytes, settings.max_audio_seconds)
    finally:
        audio.file.close()  # deletes Starlette's spooled temp file
    controller.ensure_ready()  # fail with a real 503 before any streaming starts
    if not stream:
        return controller.process(samples, language)
    lines = (json.dumps(e, ensure_ascii=False) + "\n" for e in controller.stream(samples, language))
    return StreamingResponse(lines, media_type="application/x-ndjson", headers={"X-Accel-Buffering": "no"})
