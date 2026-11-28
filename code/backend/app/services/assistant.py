"""Handoff Q&A ("Ask AI"): extractive retrieval over a patient's own records.

No language model and no network: the question is answered from structured data
when it is about allergies, medications or vitals, and otherwise by ranking the
sentences of the patient's saved handoffs by TF-IDF overlap with the question.
Every answer lists the handoff it came from, so nothing is invented.
"""
from __future__ import annotations

import math
import re
from collections import Counter
from typing import Dict, List

STOP = set("a an the is are was were of to in on at for and or what when who how did does do has have had with this that it be been".split())


def _tokens(text: str) -> List[str]:
    return [t for t in re.findall(r"[a-z0-9]+", text.lower()) if t not in STOP]


def rank_sentences(question: str, docs: List[Dict], top_k: int = 3) -> List[Dict]:
    """docs: [{'text','source','when'}] -> top_k best matching sentence dicts."""
    q = _tokens(question)
    if not q or not docs:
        return []
    df: Counter = Counter()
    for d in docs:
        df.update(set(_tokens(d["text"])))
    n = len(docs)
    scored = []
    for d in docs:
        toks = Counter(_tokens(d["text"]))
        if not toks:
            continue
        s = sum((1 + math.log(toks[t])) * math.log(1 + n / df[t]) for t in q if t in toks)
        if s > 0:
            scored.append((s / math.sqrt(sum(toks.values())), d))
    scored.sort(key=lambda x: x[0], reverse=True)
    return [dict(d, score=round(s, 3)) for s, d in scored[:top_k]]


def sentences_from_handoffs(handoffs) -> List[Dict]:
    from .sbar import split_sentences
    out = []
    for h in handoffs:
        for s in split_sentences(h.transcript):
            out.append({"text": s, "source": h.id, "when": h.created_at.isoformat(timespec="minutes")})
    return out
