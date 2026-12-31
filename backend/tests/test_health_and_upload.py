import json

import pytest

from app.api.routes.voice import get_voice_controller
from app.controllers.voice_controller import VoiceController
from app.services.extraction_service import ExtractionService
from app.services.speech_service import FasterWhisperSpeechService
from app.services.translation_service import IndicTrans2TranslationService
from app.main import app
from tests.conftest import make_wav

URL = "/api/v1/voice/process"


def post(client, data, mime="audio/wav", language="kn", url=URL):
    return client.post(url, files={"audio": ("a.wav", data, mime)}, data={"language": language})


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


@pytest.mark.parametrize("data,mime,status,code", [
    (b"", "audio/wav", 400, "empty_audio"),
    (b"hello", "text/plain", 415, "unsupported_audio"),
    (b"#EXTM3U\nfile:///etc/passwd", "audio/webm", 415, "invalid_audio"),
    (b"RIFF\x00\x00\x00\x00WAVEjunk", "audio/wav", 422, "corrupt_audio"),
    (make_wav(0.1), "audio/wav", 422, "audio_too_short"),
    (make_wav(1, amplitude=0), "audio/wav", 422, "silent_audio"),
    (make_wav(121), "audio/wav", 413, "audio_too_long"),
])
def test_upload_validation(client, fake_models, data, mime, status, code):
    response = post(client, data, mime)
    assert (response.status_code, response.json()["error"]["code"]) == (status, code)


def test_oversized_request_rejected(client, fake_models):
    assert post(client, b"\0" * (11 * 1024 * 1024)).status_code == 413


def test_unsupported_language(client, fake_models):
    response = post(client, make_wav(), language="fr")
    assert response.status_code == 422
    assert response.json()["error"]["details"][0]["field"] == "language"


def test_missing_audio(client, fake_models):
    assert client.post(URL, data={"language": "kn"}).status_code == 422


def test_pipeline_json(client, fake_models):
    body = post(client, make_wav()).json()
    assert body["translation"] == "My name is Ravi."
    assert body["fields"]["full_name"]["value"] == "Ravi"
    assert body["fields"]["phone_number"] == {"value": "", "status": "missing", "note": ""}


def test_pipeline_stream_reports_stages(client, fake_models):
    response = post(client, make_wav(), url=URL + "?stream=true")
    events = [json.loads(line) for line in response.text.splitlines()]
    assert [e.get("stage", e["event"]) for e in events] == [
        "transcribing", "transcription", "translating", "translation", "extracting", "result"]


def test_stream_failure_becomes_error_event(client, fake_models):
    def boom(*_):
        raise RuntimeError("private data")
    fake_models.translation.translate = boom
    response = post(client, make_wav(), url=URL + "?stream=true")
    last = json.loads(response.text.splitlines()[-1])
    assert last["event"] == "error" and "private" not in response.text


def test_missing_models_give_503_not_fake_output(client, tmp_path):
    controller = VoiceController(
        FasterWhisperSpeechService(tmp_path), IndicTrans2TranslationService(tmp_path), ExtractionService())
    app.dependency_overrides[get_voice_controller] = lambda: controller
    response = post(client, make_wav())
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "model_not_ready"
