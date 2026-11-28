"""Speech-to-text service: local faster-whisper, model loaded once and cached.

Kept behind a small interface so tests (and machines without the model) can
swap in a stub with `set_transcriber`.
"""
from __future__ import annotations

from typing import Callable, Optional, Tuple

from ..config import settings

# (path, language) -> (transcript, detected_language, probability)
Transcriber = Callable[[str, Optional[str]], Tuple[str, str, float]]

_model = None
_override: Optional[Transcriber] = None


def set_transcriber(fn: Optional[Transcriber]) -> None:
    global _override
    _override = fn


def _get_model():
    global _model
    if _model is None:
        from faster_whisper import WhisperModel
        _model = WhisperModel(settings.whisper_model, device="cpu", compute_type="int8")
    return _model


def transcribe_file(path: str, language: Optional[str] = None) -> Tuple[str, str, float]:
    if _override is not None:
        return _override(path, language)
    model = _get_model()
    segments, info = model.transcribe(path, beam_size=5, language=language or None)
    text = " ".join(s.text.strip() for s in segments).strip()
    return text, info.language, round(float(info.language_probability), 3)
