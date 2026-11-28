"""Deterioration risk scoring.

A transparent, rule-based early-warning score modelled on the structure of the
NHS NEWS2 chart (scored vital-sign bands summed into one number), extended with
flags for phrases a nurse uses when a patient is worsening. It is deterministic
and every point is explained, so a nurse can see *why* a patient is flagged.

This is an academic prototype heuristic. It has NOT been clinically validated
and must not be used to make care decisions.
"""
from __future__ import annotations

import re
from typing import Dict, List, Optional, Tuple

# (lower_bound_inclusive, upper_bound_inclusive, points)
_RR = [(0, 8, 3), (9, 11, 1), (12, 20, 0), (21, 24, 2), (25, 999, 3)]
_SPO2 = [(0, 91, 3), (92, 93, 2), (94, 95, 1), (96, 100, 0)]
_SBP = [(0, 90, 3), (91, 100, 2), (101, 110, 1), (111, 219, 0), (220, 999, 3)]
_HR = [(0, 40, 3), (41, 50, 1), (51, 90, 0), (91, 110, 1), (111, 130, 2), (131, 999, 3)]
_TEMP = [(0.0, 35.0, 3), (35.01, 36.0, 1), (36.01, 38.0, 0), (38.01, 39.0, 1), (39.01, 99.0, 2)]

CONSCIOUSNESS = re.compile(r"\b(confused|confusion|drowsy|unresponsive|altered|agitated|disoriented|lethargic)\b", re.I)
OXYGEN = re.compile(r"\b(on oxygen|supplemental oxygen|oxygen therapy|nasal cannula|face mask|non[- ]?rebreather|on o2|\d+\s*l(?:itres|iters)?\s*(?:of\s*)?oxygen)\b", re.I)
CONCERN = [
    (re.compile(r"\b(deteriorat\w*|worsening|getting worse|worse)\b", re.I), "Nurse reports deterioration"),
    (re.compile(r"\bchest pain\b", re.I), "Chest pain reported"),
    (re.compile(r"\b(short(?:ness)? of breath|breathless\w*|struggling to breathe|respiratory distress)\b", re.I), "Breathing difficulty reported"),
    (re.compile(r"\b(escalat\w+|rapid response|call the doctor|urgent review|inform the doctor)\b", re.I), "Escalation requested"),
    (re.compile(r"\b(bleeding|haemorrhag\w+|hemorrhag\w+)\b", re.I), "Bleeding reported"),
]


# A sentence such as "call the doctor if she gets worse" is a contingency plan, not a
# finding, so it must not add concern points. Markers are in the canonical form used by
# hindi.normalise (no nukta).
_CONDITIONAL = re.compile(
    r"\b(?:if|in case|incase|should (?:he|she|it|they|the patient)|whenever|unless|if needed|as needed)\b|"
    r"अगर|यदि|जरूरत पडने पर|जरूरत पडे|आवश्यकता पडने पर", re.I)


def _without_contingencies(text: str) -> str:
    sentences = re.split(r"(?<=[.!?\u0964])\s+", text)
    return " ".join(s for s in sentences if not _CONDITIONAL.search(s))


def _num(text: Optional[str]) -> Optional[float]:
    if not text:
        return None
    m = re.search(r"\d+(?:\.\d+)?", str(text))
    return float(m.group()) if m else None


def _band(value: float, table) -> int:
    for lo, hi, pts in table:
        if lo <= value <= hi:
            return pts
    return 0


def parse_vitals(entities_vitals: Dict[str, str]) -> Dict[str, Optional[float]]:
    """Convert the summariser's display strings into numbers."""
    out: Dict[str, Optional[float]] = {
        "heart_rate": _num(entities_vitals.get("heart_rate")),
        "respiratory_rate": _num(entities_vitals.get("respiratory_rate")),
        "spo2": _num(entities_vitals.get("spo2")),
        "temperature_c": None, "systolic": None, "diastolic": None,
    }
    t = entities_vitals.get("temperature")
    if t:
        val = _num(t)
        if val is not None:
            if "F" in t.upper() and "C" not in t.upper().replace("°", ""):
                val = round((val - 32) * 5 / 9, 1)
            elif val > 45:           # a bare reading like 99 is Fahrenheit
                val = round((val - 32) * 5 / 9, 1)
            out["temperature_c"] = val
    bp = re.match(r"\s*(\d{2,3})\s*/\s*(\d{2,3})", entities_vitals.get("blood_pressure", ""))
    if bp:
        out["systolic"], out["diastolic"] = float(bp.group(1)), float(bp.group(2))
    return out


def assess(vitals: Dict[str, Optional[float]], transcript: str) -> Dict:
    """Return {score, level, explanation[list of strings], components}."""
    explanation: List[str] = []
    score = 0
    max_single = 0

    def add(label: str, value, table, unit: str = ""):
        nonlocal score, max_single
        if value is None:
            return
        pts = _band(value, table)
        score += pts
        max_single = max(max_single, pts)
        if pts:
            explanation.append(f"{label} {value:g}{unit}: +{pts}")

    add("Respiratory rate", vitals.get("respiratory_rate"), _RR, "/min")
    add("SpO2", vitals.get("spo2"), _SPO2, "%")
    add("Systolic BP", vitals.get("systolic"), _SBP, " mmHg")
    add("Heart rate", vitals.get("heart_rate"), _HR, " bpm")
    add("Temperature", vitals.get("temperature_c"), _TEMP, " °C")

    if OXYGEN.search(transcript):
        score += 2
        explanation.append("Supplemental oxygen in use: +2")
    if CONSCIOUSNESS.search(transcript):
        score += 3
        max_single = max(max_single, 3)
        explanation.append("Altered consciousness mentioned: +3")

    concern_pts = 0
    findings = _without_contingencies(transcript)
    for pattern, label in CONCERN:
        if pattern.search(findings) and concern_pts < 4:
            concern_pts += 2
            explanation.append(f"{label}: +2")
    score += concern_pts

    nothing_to_score = score == 0 and all(v is None for v in vitals.values())
    if nothing_to_score:
        # No vital signs and no concern phrases: saying "stable" would be a false
        # reassurance, so report that the risk could not be assessed instead.
        return {"score": 0, "level": "unknown",
                "explanation": ["No vital signs were detected in this handoff, so risk was not assessed."]}
    if score >= 7:
        level = "high"
    elif score >= 5 or max_single == 3:
        level = "medium"
    else:
        level = "low"
    if not explanation:
        explanation.append("No abnormal findings detected in this handoff.")
    return {"score": score, "level": level, "explanation": explanation}


LEVEL_LABEL = {"high": "HIGH RISK", "medium": "MONITOR", "low": "STABLE", "unknown": "NOT ASSESSED",
               None: "PENDING HANDOFF"}
