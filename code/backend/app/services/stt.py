"""Speech-to-text service: local faster-whisper, model loaded once and cached.

Kept behind a small interface so tests (and machines without the model) can
swap in a stub with `set_transcriber`.
"""
from __future__ import annotations

from typing import Callable, Optional, Tuple

from ..config import settings

# (path, language) -> (transcript, detected_language, probability)
Transcriber = Callable[[str, Optional[str]], Tuple[str, str, float]]

# A short example in the target language steers Whisper towards clinical vocabulary and
# digits ("118" rather than "एकसो अठारह"). It is passed as Whisper's initial_prompt.
PROMPTS = {
    "hi": ("नर्स हैंडओवर। मरीज़ बेड 4। हार्ट रेट 118, ब्लड प्रेशर 120 बटा 80, ऑक्सीजन सैचुरेशन 98 प्रतिशत, "
           "तापमान 37.2, रेस्पिरेटरी रेट 18। पैरासिटामोल 500 मिलीग्राम, एमोक्सिसिलिन, सेफ्ट्रियाक्सोन, "
           "इंसुलिन। पेनिसिलिन से एलर्जी है।"),
}

# Languages the structuring pipeline understands. When the language is left on auto-detect and
# Whisper guesses something else (Thai, Russian, ... on accented Hindi), re-run as Hindi.
SUPPORTED = {"en", "hi"}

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
    segments, info = model.transcribe(path, beam_size=5, language=language or None,
                                      initial_prompt=PROMPTS.get(language or "") if settings.whisper_prompt else None)
    if not language and info.language not in SUPPORTED:
        segments, info = model.transcribe(path, beam_size=5, language="hi",
                                          initial_prompt=PROMPTS["hi"] if settings.whisper_prompt else None)
    text = " ".join(s.text.strip() for s in segments).strip()
    return text, info.language, round(float(info.language_probability), 3)
