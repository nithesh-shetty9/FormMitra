"""Validates an upload and decodes it to 16 kHz mono float32. Nothing is kept on disk."""
import tempfile
from pathlib import Path

import av
import numpy as np

from app.core.errors import AppError

SAMPLE_RATE = 16000
ALLOWED_TYPES = {
    "audio/webm": "matroska", "video/webm": "matroska", "audio/ogg": "ogg",
    "audio/wav": "wav", "audio/x-wav": "wav", "audio/wave": "wav",
    "audio/mp4": "mp4", "audio/x-m4a": "mp4", "audio/mpeg": "mp3",
}


def sniff_container(data: bytes) -> str | None:
    if data.startswith(b"\x1a\x45\xdf\xa3"):
        return "matroska"
    if data.startswith(b"OggS"):
        return "ogg"
    if data[:4] == b"RIFF" and data[8:12] == b"WAVE":
        return "wav"
    if data[4:8] == b"ftyp":
        return "mp4"
    if data.startswith(b"ID3") or (len(data) > 1 and data[0] == 0xFF and data[1] & 0xE0 == 0xE0):
        return "mp3"
    return None


def load_audio(data: bytes, content_type: str, max_bytes: int, max_seconds: int) -> np.ndarray:
    mime = (content_type or "").split(";")[0].strip().lower()
    if mime not in ALLOWED_TYPES:
        raise AppError(415, "unsupported_audio", "Unsupported audio format. Use WebM, Ogg, WAV, MP4 or MP3.")
    if not data:
        raise AppError(400, "empty_audio", "The recording is empty. Please record again.")
    if len(data) > max_bytes:
        raise AppError(413, "audio_too_large", f"Audio must be under {max_bytes // (1024 * 1024)} MB.")
    container_format = sniff_container(data)
    if container_format is None:
        raise AppError(415, "invalid_audio", "The file is not a recognised audio recording.")

    chunks, total = [], 0
    with tempfile.TemporaryDirectory(prefix="voice-") as directory:  # removed on exit
        path = Path(directory) / "upload.bin"
        path.write_bytes(data)
        try:
            # Forcing the sniffed format stops FFmpeg treating uploads as playlists.
            with av.open(str(path), format=container_format) as container:
                if not container.streams.audio:
                    raise AppError(415, "invalid_audio", "The file has no audio track.")
                resampler = av.AudioResampler(format="s16", layout="mono", rate=SAMPLE_RATE)
                for frame in container.decode(audio=0):
                    for out in resampler.resample(frame):
                        chunks.append(out.to_ndarray().reshape(-1))
                        total += chunks[-1].size
                    if total > max_seconds * SAMPLE_RATE:
                        raise AppError(413, "audio_too_long", f"Recordings are limited to {max_seconds} seconds.")
                for out in resampler.resample(None):
                    chunks.append(out.to_ndarray().reshape(-1))
        except AppError:
            raise
        except Exception as exc:  # PyAV raises many types for corrupt input
            raise AppError(422, "corrupt_audio", "The recording could not be decoded. Please record again.") from exc

    audio = np.concatenate(chunks).astype(np.float32) / 32768.0 if chunks else np.empty(0, np.float32)
    if audio.size < SAMPLE_RATE // 2:
        raise AppError(422, "audio_too_short", "The recording is too short. Speak for at least a second.")
    if float(np.sqrt(np.mean(audio**2))) < 0.001:
        raise AppError(422, "silent_audio", "No sound was captured. Check your microphone.")
    return audio
