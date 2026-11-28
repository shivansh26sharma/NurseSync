"""Optional local language-model summary (Ollama).

The rule-based SBAR structuring in sbar.py always runs. This module adds a short
narrative *draft* on top, produced by a model that runs on the same server so no
patient text leaves the institution. The draft is a suggestion: the nurse edits it
before saving, and it is stored separately from the SBAR record.

Safety checks (see check_grounding): a language model can state things that were
never said. Every number in the draft must appear in the transcript, and the
response carries warnings for anything that does not, so the nurse can see it.
"""
from __future__ import annotations

import json
import re
import urllib.error
import urllib.request
from typing import Callable, Dict, List, Optional

from ..config import settings
from .hindi import canon

SYSTEM_PROMPT = (
    "You summarise a nurse's spoken shift handoff for the incoming nurse. "
    "Use ONLY facts stated in the transcript. Never add diagnoses, drugs, doses, "
    "numbers or advice that are not in the transcript. Copy numbers and drug names "
    "exactly. Write 3 to 5 short plain sentences covering: who the patient is and why "
    "they are in, current condition and vitals, medications and allergies, and what "
    "the next shift must do. If something is not mentioned, leave it out. "
    "Write the summary in the same language and script as the transcript (Hindi in Devanagari, "
    "Hinglish in Roman letters, English in English); keep English drug names and units as spoken. "
    "Output the summary only, no headings or preamble."
)


class LLMUnavailable(Exception):
    """Raised when the model cannot be reached or returns nothing."""


def is_enabled() -> bool:
    return settings.llm_enabled


def _ollama_chat(transcript: str) -> str:
    body = json.dumps({
        "model": settings.llm_model, "stream": False,
        "options": {"temperature": 0, "num_predict": 300},
        "messages": [{"role": "system", "content": SYSTEM_PROMPT},
                     {"role": "user", "content": "Transcript:\n" + transcript}],
    }).encode()
    req = urllib.request.Request(settings.ollama_url.rstrip("/") + "/api/chat", data=body,
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=settings.llm_timeout) as resp:
            data = json.loads(resp.read().decode())
    except (urllib.error.URLError, TimeoutError, OSError, ValueError) as exc:
        raise LLMUnavailable(
            f"Could not reach the language model at {settings.ollama_url} "
            f"(is Ollama running and is '{settings.llm_model}' pulled?)") from exc
    text = ((data.get("message") or {}).get("content") or "").strip()
    if not text:
        raise LLMUnavailable("The language model returned an empty response")
    return text


# Swappable so tests need no model: llm.set_generator(lambda t: "stub")
_generator: Callable[[str], str] = _ollama_chat


def set_generator(fn: Optional[Callable[[str], str]]) -> None:
    global _generator
    _generator = fn or _ollama_chat


_NUM = re.compile(r"\d+(?:\.\d+)?")


def check_grounding(summary: str, transcript: str) -> List[str]:
    """Return warnings for numbers in the summary that the transcript never contains."""
    summary, transcript = canon(summary), canon(transcript)      # Devanagari digits -> 0-9
    src = set(_NUM.findall(transcript))
    # spoken forms such as "ninety two" cannot be matched, so only flag digits
    bad = sorted({n for n in _NUM.findall(summary) if n not in src})
    return [f"Number '{n}' does not appear in the transcript - please verify" for n in bad]


def generate_summary(transcript: str) -> Dict:
    text = _generator(transcript.strip()).strip()
    return {"summary": text, "model": settings.llm_model,
            "warnings": check_grounding(text, transcript)}
