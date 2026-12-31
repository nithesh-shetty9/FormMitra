from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.routes.voice import get_voice_controller
from app.controllers.voice_controller import VoiceController
from app.core.database import get_session
from app.core.errors import ModelNotReadyError, log_exception

router = APIRouter(tags=["health"])


@router.get("/health")
def health():
    """Liveness: the API process is running."""
    return {"status": "ok"}


@router.get("/health/ready")
def ready(
    session: Session = Depends(get_session),
    voice: VoiceController = Depends(get_voice_controller),
):
    """Readiness: database reachable and model files present (does not load the models)."""
    checks = {}
    try:
        session.execute(text("SELECT 1 FROM submissions LIMIT 1"))
        checks["database"] = "ok"
    except Exception as exc:
        log_exception("readiness", exc)
        checks["database"] = "unavailable or not migrated"
    for name, service in (("speech_model", voice.speech), ("translation_model", voice.translation)):
        try:
            service.ensure_ready()
            checks[name] = "files present"
        except ModelNotReadyError as exc:
            checks[name] = exc.message
    ok = checks["database"] == "ok" and checks["speech_model"] == checks["translation_model"] == "files present"
    return JSONResponse({"status": "ready" if ok else "not_ready", "checks": checks}, status_code=200 if ok else 503)
