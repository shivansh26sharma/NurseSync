"""Rule-based SBAR summariser for NurseSync AI.

Turns a free-spoken nurse handoff transcript into the standard SBAR clinical
structure (Situation, Background, Assessment, Recommendation), extracts the
medical entities mentioned, and scores how complete the handoff was.

Everything here is deterministic and runs locally - no model download, no API
call, no network. That is deliberate: a handoff transcript contains protected
patient health information, so it is processed on the same machine that
transcribed it.

This module implements the "Extract Medical Entities (NLP)" and "Generate SBAR
Handoff" activities from the project's UML activity diagram.
"""

from __future__ import annotations

import re
from typing import Dict, List

from . import hindi

# --------------------------------------------------------------------------
# Clinical vocabulary
#
# Each SBAR section has cue phrases. A sentence is scored against all four
# sections and assigned to whichever scores highest, so the classifier
# degrades gracefully instead of dropping sentences it cannot place.
# --------------------------------------------------------------------------

SITUATION_CUES = [
    "bed", "room", "ward", "admitted", "presenting", "complains of", "complaining",
    "currently", "right now", "at the moment", "reports", "c/o", "is a", "year old",
    "years old", "shift", "handing over", "patient in",
]

BACKGROUND_CUES = [
    "history", "history of", "known", "diagnosed", "diagnosis", "past", "previously",
    "chronic", "since", "admitted on", "underwent", "post-op", "post op", "surgery",
    "operation", "allergic", "allergy", "allergies", "comorbid", "background",
]

ASSESSMENT_CUES = [
    "stable", "unstable", "improving", "deteriorating", "worsening", "better", "worse",
    "appears", "looks", "seems", "afebrile", "febrile", "alert", "oriented", "drowsy",
    "responsive", "unresponsive", "pain score", "saturating", "maintaining", "tolerating",
    "no distress", "in distress", "concern", "concerned", "suspect", "likely",
]

RECOMMENDATION_CUES = [
    "continue", "monitor", "watch", "check", "review", "follow up", "follow-up",
    "needs", "requires", "please", "should", "must", "due", "scheduled", "plan",
    "next dose", "repeat", "escalate", "inform", "call", "notify", "arrange",
    "keep", "ensure", "start", "stop", "hold", "discharge", "consult", "order",
]

# Common drug-name suffixes - catches most generics without a drug database.
DRUG_SUFFIXES = (
    "cillin", "mycin", "micin", "cycline", "azole", "oxacin", "sartan", "pril",
    "olol", "pine", "statin", "prazole", "parin", "dipine", "formin", "tidine",
    "asone", "onide", "profen", "codone", "morphine", "caine", "azepam", "cetam", "toin",
)

KNOWN_DRUGS = {
    "paracetamol", "acetaminophen", "ibuprofen", "aspirin", "insulin", "heparin",
    "warfarin", "metformin", "furosemide", "lasix", "morphine", "fentanyl",
    "tramadol", "ondansetron", "pantoprazole", "omeprazole", "ceftriaxone",
    "amoxicillin", "azithromycin", "vancomycin", "metronidazole", "dexamethasone",
    "prednisolone", "hydrocortisone", "salbutamol",
    "oxygen", "saline", "dextrose", "potassium", "magnesium", "antibiotics",
    "antibiotic", "analgesia", "painkiller", "painkillers",
}

ROUTE_WORDS = {
    "iv", "i.v.", "intravenous", "oral", "orally", "po", "p.o.", "im", "i.m.",
    "intramuscular", "subcutaneous", "sc", "s/c", "nebulised", "nebulized",
    "topical", "sublingual", "ng", "peg",
}

# --------------------------------------------------------------------------
# Vital-sign patterns
# --------------------------------------------------------------------------

VITAL_PATTERNS = {
    "blood_pressure": re.compile(
        r"\b(?:bp|blood\s*pressure)\D{0,15}(\d{2,3})\s*(?:/|over|by)\s*(\d{2,3})\b", re.I),
    "heart_rate": re.compile(
        r"\b(?:hr|heart\s*rate|pulse)\D{0,15}(\d{2,3})\b", re.I),
    "temperature": re.compile(
        r"\b(?:temp(?:erature)?|fever)\D{0,15}(\d{2,3}(?:\.\d)?)\s*(?:°|deg(?:rees)?)?\s*([cf])?\b", re.I),
    "spo2": re.compile(
        r"\b(?:spo2|sats?|o2\s*sats?|oxygen\s*saturation|saturating(?:\s*at)?)\D{0,15}(\d{2,3})\s*%?", re.I),
    "respiratory_rate": re.compile(
        r"\b(?:rr|resp(?:iratory)?\s*rate|breathing)\D{0,15}(\d{1,2})\b", re.I),
    "pain_score": re.compile(
        r"\bpain\s*(?:score|level)?\D{0,12}(\d{1,2})\s*(?:/|out\s*of)\s*10\b", re.I),
    "blood_sugar": re.compile(
        r"\b(?:blood\s*sugar|glucose|bsl|cbg|sugar)\D{0,15}(\d{2,3}(?:\.\d)?)\b", re.I),
}

DOSE_PATTERN = re.compile(
    r"\b(\d+(?:\.\d+)?)\s*(mg|mcg|g|ml|units?|iu|tablets?|puffs?|drops?)\b", re.I)

TIME_PATTERN = re.compile(
    r"\b(?:at\s*)?(\d{1,2}(?::\d{2})?\s*(?:am|pm)|\d{1,2}:\d{2}|"
    r"every\s*\d+\s*(?:hour|hr|h|minute|min)s?|"
    r"(?:once|twice|thrice|three\s*times|four\s*times)\s*(?:a|per)\s*day|"
    r"bd|tds|qds|od|prn|stat|nocte|morning|evening|night|overnight|tonight)\b", re.I)

ALLERGY_PATTERN = re.compile(
    r"\ballerg(?:ic|y|ies)\s*(?:to\s*)?([a-z\u0900-\u097F\s,\-]{2,60}?)(?:\.|,|;|$|\band\b(?!\s*\w+\s*allerg))", re.I)

NEGATION_PATTERN = re.compile(
    r"\b(?:no|not|without|denies|nil|none|negative\s*for|nkda)\b", re.I)


# --------------------------------------------------------------------------
# Sentence handling
# --------------------------------------------------------------------------

def split_sentences(text: str) -> List[str]:
    """Split a transcript into sentences.

    Whisper punctuates reasonably well, but speech is run-on, so we also break
    on strong conjunctions that typically start a new clinical statement.
    """
    text = re.sub(r"\s+", " ", text.strip())
    if not text:
        return []
    parts = re.split(r"(?<=[.!?\u0964])\s+", text)
    # Whisper often drops Hindi full stops, producing one long run-on. Break after common
    # sentence-final verbs when a Devanagari sentence is long.
    broken: List[str] = []
    for part in parts:
        if len(part.split()) > 16 and re.search(r"[\u0900-\u097F]", part):
            part = re.sub(r"(?<![\u0900-\u097F])(है|हैं|दें|रखें|करें|बुलाएं)(?![\u0900-\u097F])\s*,?\s+(?=\S)",
                          lambda m: m.group(1) + "\u0964\n", part)
            broken.extend(x for x in part.split("\n") if x.strip())
        else:
            broken.append(part)
    parts = broken
    out: List[str] = []
    for part in parts:
        # a long run-on clause is split further on discourse markers
        if len(part.split()) > 28:
            sub = re.split(r",\s*(?=(?:and\s+)?(?:please|continue|monitor|watch|"
                           r"check|review|needs|requires|next|plan|she|he|they)\b)", part, flags=re.I)
            out.extend(s for s in sub if s.strip())
        else:
            out.append(part)
    return [s.strip(" ,;") for s in out if s.strip(" ,;")]


def _score(sentence: str, cues: List[str]) -> int:
    """Count cue phrases present as whole words.

    Word boundaries matter: a substring test lets "checking in" match the
    recommendation cue "check", pushing chit-chat into the plan section.
    """
    low = sentence.lower()
    return sum(1 for cue in cues if re.search(rf"\b{re.escape(cue)}\b", low))


def _is_medication_statement(sentence: str) -> bool:
    """True for 'on paracetamol 1 g orally every six hours' and similar."""
    has_drug = any(
        w.lower() in KNOWN_DRUGS or w.lower().endswith(DRUG_SUFFIXES)
        for w in re.findall(r"[A-Za-z][A-Za-z\-']+", sentence))
    if not has_drug:
        return False
    return bool(DOSE_PATTERN.search(sentence)
                or TIME_PATTERN.search(sentence)
                or any(re.search(rf"\b{re.escape(r)}\b", sentence, re.I) for r in ROUTE_WORDS))


def classify(sentence: str) -> str:
    """Assign one sentence to an SBAR section."""
    scores = {
        "recommendation": _score(sentence, RECOMMENDATION_CUES),
        "background": _score(sentence, BACKGROUND_CUES),
        "assessment": _score(sentence, ASSESSMENT_CUES),
        "situation": _score(sentence, SITUATION_CUES),
    }
    # An explicit drug + dose/route/timing statement is an ongoing instruction
    # for the incoming nurse, so it belongs in the plan unless the sentence is
    # more strongly an assessment.
    if _is_medication_statement(sentence) and scores["assessment"] <= scores["recommendation"]:
        return "recommendation"

    best = max(scores, key=lambda k: scores[k])
    if scores[best] == 0:
        # No cue matched. A sentence carrying numbers is almost always an
        # observation; anything else is context for the incoming nurse.
        return "assessment" if any(p.search(sentence) for p in VITAL_PATTERNS.values()) else "situation"
    return best


# --------------------------------------------------------------------------
# Entity extraction
# --------------------------------------------------------------------------

def extract_vitals(text: str) -> Dict[str, str]:
    vitals: Dict[str, str] = {}
    for name, pattern in VITAL_PATTERNS.items():
        m = pattern.search(text)
        if not m:
            continue
        if name == "blood_pressure":
            vitals[name] = f"{m.group(1)}/{m.group(2)} mmHg"
        elif name == "temperature":
            unit = (m.group(2) or "C").upper()
            vitals[name] = f"{m.group(1)}°{unit}"
        elif name == "spo2":
            vitals[name] = f"{m.group(1)}%"
        elif name == "heart_rate":
            vitals[name] = f"{m.group(1)} bpm"
        elif name == "respiratory_rate":
            vitals[name] = f"{m.group(1)} /min"
        elif name == "pain_score":
            vitals[name] = f"{m.group(1)}/10"
        else:
            vitals[name] = m.group(1)
    return vitals


def extract_medications(text: str) -> List[Dict[str, str]]:
    """Find drug mentions and attach any dose, route or timing stated nearby.

    Drugs named only as allergies are excluded - "allergic to penicillin"
    must never surface as a medication the patient is receiving.
    """
    allergy_terms = " ".join(extract_allergies(text)).lower()

    meds: List[Dict[str, str]] = []
    seen = set()

    def is_drug(w: str) -> bool:
        return w.lower() in KNOWN_DRUGS or w.lower().endswith(DRUG_SUFFIXES)

    for sentence in split_sentences(text):
        # skip the allergy clause itself
        if re.search(r"\ballerg(?:ic|y|ies)\b", sentence, re.I):
            continue
        words = re.findall(r"[A-Za-z][A-Za-z\-']+", sentence)
        # "give ceftriaxone 1 g IV and insulin 8 units" - each drug takes the dose, route
        # and timing from its own clause, not from the first drug in the sentence.
        n_drugs = len({w.lower() for w in words if is_drug(w)})
        clauses = re.split(r"\s+(?:and|aur)\s+|;", sentence) if n_drugs > 1 else [sentence]
        for clause in clauses:
            for word in re.findall(r"[A-Za-z][A-Za-z\-']+", clause):
                low = word.lower()
                if not is_drug(word) or low in seen or low in allergy_terms:
                    continue
                # "oxygen saturation" is a vital sign, not oxygen therapy
                if low == "oxygen" and re.search(r"\boxygen\s+sat", clause, re.I) and not re.search(
                        r"\b(?:on|give|start|put on|titrate)\s+(?:supplemental\s+)?oxygen\b|\d\s*l(?:itres|iters)?\b", clause, re.I):
                    continue
                seen.add(low)
                entry = {"name": word.title()}
                dose = DOSE_PATTERN.search(clause)
                if dose:
                    entry["dose"] = f"{dose.group(1)} {dose.group(2).lower()}"
                route = next((r for r in ROUTE_WORDS if re.search(rf"\b{re.escape(r)}\b", clause, re.I)), None)
                if route:
                    entry["route"] = route.upper() if len(route) <= 3 else route.title()
                when = TIME_PATTERN.search(clause)
                if when:
                    entry["timing"] = when.group(1)
                meds.append(entry)
    return meds


def extract_allergies(text: str) -> List[str]:
    if re.search(r"\bnkda\b|\bno known (?:drug )?allerg", text, re.I):
        return ["No known drug allergies"]
    found: List[str] = []
    for m in ALLERGY_PATTERN.finditer(text):
        window = text[max(0, m.start() - 30):m.start()]
        if NEGATION_PATTERN.search(window):
            continue
        item = m.group(1).strip(" .,;")
        if item and len(item) < 60:
            found.append(item.title())
    return found


def extract_tasks(text: str) -> List[str]:
    """Pull out the actionable items the incoming nurse must not miss."""
    tasks: List[str] = []
    for sentence in split_sentences(text):
        low = sentence.lower()
        if any(re.search(rf"\b{re.escape(cue)}\b", low) for cue in RECOMMENDATION_CUES):
            tasks.append(sentence.rstrip(".") + ".")
    return tasks


# --------------------------------------------------------------------------
# Completeness
# --------------------------------------------------------------------------

COMPLETENESS_FIELDS = {
    "situation":      ("Situation described",        lambda s, e: bool(s["situation"])),
    "background":     ("Clinical background given",  lambda s, e: bool(s["background"])),
    "assessment":     ("Assessment stated",          lambda s, e: bool(s["assessment"])),
    "recommendation": ("Recommendation / plan given", lambda s, e: bool(s["recommendation"])),
    "vitals":         ("Vital signs mentioned",      lambda s, e: bool(e["vitals"])),
    "medications":    ("Medications mentioned",      lambda s, e: bool(e["medications"])),
    "allergies":      ("Allergy status stated",      lambda s, e: bool(e["allergies"])),
}


def summarise(transcript: str) -> Dict:
    """Turn a raw transcript into a structured SBAR handoff record."""
    transcript = (transcript or "").strip()
    if not transcript:
        return {
            "sbar": {k: [] for k in ("situation", "background", "assessment", "recommendation")},
            "entities": {"vitals": {}, "medications": [], "allergies": [], "tasks": []},
            "completeness": {"score": 0, "present": [], "missing": [l for l, _ in COMPLETENESS_FIELDS.values()]},
            "narrative": "",
        }

    sbar: Dict[str, List[str]] = {
        "situation": [], "background": [], "assessment": [], "recommendation": [],
    }
    shown = split_sentences(transcript)
    if hindi.needs_normalising(transcript):
        # Hindi / Hinglish: analyse a normalised English rendering, but keep the
        # nurse's own words for display.
        analysed = [hindi.normalise(s) for s in shown]
        analysis_text = ". ".join(a.rstrip(" .!?\u0964") for a in analysed if a.strip()) + "."
    else:
        analysed = shown
        analysis_text = transcript
    for i, (sentence, probe) in enumerate(zip(shown, analysed)):
        # By SBAR convention a handoff opens by identifying the patient, so the
        # first sentence is the Situation whenever it names a bed, ward, room or
        # admission. Without this, "post-op day two" pulls the opening line into
        # Background and Situation is wrongly reported as missing.
        if i == 0 and re.search(r"\b(?:bed|ward|room|patient|admitted|post[- ]?op|day\s+\w+)\b",
                                probe, re.I):
            section = "situation"
        else:
            section = classify(probe)
        sbar[section].append(sentence.rstrip(".") + ("" if sentence.rstrip().endswith("\u0964") else "."))

    entities = {
        "vitals": extract_vitals(analysis_text),
        "medications": extract_medications(analysis_text),
        "allergies": extract_allergies(analysis_text),
        "tasks": [shown[i].rstrip(".") + "." for i, a in enumerate(analysed)
                  if any(re.search(rf"\b{re.escape(cue)}\b", a.lower()) for cue in RECOMMENDATION_CUES)],
    }

    present, missing = [], []
    for label, test in COMPLETENESS_FIELDS.values():
        (present if test(sbar, entities) else missing).append(label)
    score = round(100 * len(present) / len(COMPLETENESS_FIELDS))

    return {
        "sbar": sbar,
        "entities": entities,
        "completeness": {"score": score, "present": present, "missing": missing},
        "narrative": build_narrative(sbar, entities),
        "analysis_text": analysis_text,
    }


def build_narrative(sbar: Dict[str, List[str]], entities: Dict) -> str:
    """Render the SBAR record as plain text, for copying into a chart."""
    lines: List[str] = []
    titles = {
        "situation": "SITUATION", "background": "BACKGROUND",
        "assessment": "ASSESSMENT", "recommendation": "RECOMMENDATION",
    }
    for key, title in titles.items():
        lines.append(f"{title}:")
        lines.extend(f"  - {s}" for s in sbar[key]) if sbar[key] else lines.append("  - Not stated in this handoff.")
        lines.append("")
    v = entities["vitals"]
    if v:
        lines.append("VITALS: " + ", ".join(f"{k.replace('_', ' ').title()} {val}" for k, val in v.items()))
    if entities["medications"]:
        meds = "; ".join(
            " ".join(filter(None, [m.get("name"), m.get("dose"), m.get("route"), m.get("timing")]))
            for m in entities["medications"])
        lines.append("MEDICATIONS: " + meds)
    if entities["allergies"]:
        lines.append("ALLERGIES: " + ", ".join(entities["allergies"]))
    return "\n".join(lines).strip()
