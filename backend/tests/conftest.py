"""Model fakes live only here. The application itself never returns fake AI output."""
import io
import os
import wave

import numpy as np
import pytest

TEST_DB = os.getenv("TEST_DATABASE_URL", "")
# Never fall back to the development database: tests drop tables.
os.environ["DATABASE_URL"] = TEST_DB or "postgresql+psycopg://unused@127.0.0.1:1/unused"
# Most tests exercise other behaviour; test_auth.py switches this back on.
os.environ["AUTH_REQUIRED"] = "false"

from fastapi.testclient import TestClient  # noqa: E402

from app.api.routes.voice import get_voice_controller  # noqa: E402
from app.controllers.voice_controller import VoiceController  # noqa: E402
from app.core.database import Base, get_engine  # noqa: E402
from app.main import app  # noqa: E402
from app.services.extraction_service import ExtractionService  # noqa: E402
from app.services.speech_service import Transcription  # noqa: E402


class FakeSpeech:
    def ensure_ready(self): pass

    def transcribe(self, audio, language):
        return Transcription("ನನ್ನ ಹೆಸರು ರವಿ", language, 0.9)


class FakeTranslation:
    def ensure_ready(self): pass

    def translate(self, text, language):
        return "My name is Ravi."


def make_wav(seconds=1.0, amplitude=0.3) -> bytes:
    t = np.arange(int(16000 * seconds)) / 16000
    samples = (amplitude * np.sin(2 * np.pi * 440 * t) * 32767).astype(np.int16)
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(16000)
        out.writeframes(samples.tobytes())
    return buffer.getvalue()


@pytest.fixture
def client():
    with TestClient(app, raise_server_exceptions=False) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def fake_models():
    controller = VoiceController(FakeSpeech(), FakeTranslation(), ExtractionService())
    app.dependency_overrides[get_voice_controller] = lambda: controller
    return controller


@pytest.fixture
def database():
    if not TEST_DB:
        pytest.skip("Set TEST_DATABASE_URL to a disposable PostgreSQL database")
    Base.metadata.drop_all(get_engine())
    Base.metadata.create_all(get_engine())
    yield
    Base.metadata.drop_all(get_engine())
