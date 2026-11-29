"""The handoff pipeline: transcript -> SBAR -> entities -> risk -> database.

This is the "Extract Medical Entities", "Generate SBAR Handoff", "Assess Risk"
and "Update Timeline" sequence from the project's activity diagram.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Optional

from sqlalchemy.orm import Session

from .. import models
from ..config import settings
from . import risk as risk_svc
from . import sbar as sbar_svc
from .. import serializers

RECORDING_NAME = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}_[\w.\-]{1,80}$")


def sniff_audio_type(path: Path) -> str:
    """Browsers differ: Chrome records WebM/Opus, Safari records MP4/AAC. Detect from the file header."""
    head = path.read_bytes()[:12]
    if head[4:8] == b"ftyp":
        return "audio/mp4"
    if head[:4] == b"OggS":
        return "audio/ogg"
    if head[:4] == b"RIFF":
        return "audio/wav"
    return "audio/webm"


def resolve_recording(name: str) -> Optional[Path]:
    """Only accept names this server generated: blocks path traversal."""
    if not RECORDING_NAME.match(name or ""):
        return None
    path = settings.upload_dir / name
    return path if path.is_file() else None


def process_handoff(db: Session, patient: models.Patient, user: models.User, transcript: str,
                    language: str = "", recording_file: Optional[str] = None,
                    ai_summary: str = "", ai_model: str = "") -> models.Handoff:
    result = sbar_svc.summarise(transcript)
    entities = result["entities"]

    handoff = models.Handoff(
        patient_id=patient.id, user_id=user.id, transcript=transcript.strip(), language=language or "",
        sbar_json=json.dumps({"sbar": result["sbar"], "entities": entities,
                              "completeness": result["completeness"]}),
        narrative=result["narrative"], ai_summary=(ai_summary or "").strip(),
        ai_model=ai_model if (ai_summary or "").strip() else "", completeness=result["completeness"]["score"])
    db.add(handoff)
    db.flush()

    if recording_file:
        path = resolve_recording(recording_file)
        if path:
            db.add(models.AudioRecording(handoff_id=handoff.id, file_name=path.name,
                                         size_bytes=path.stat().st_size, content_type=sniff_audio_type(path)))

    prev_risk = serializers.latest_risk(db, patient.id)
    db.add(models.TimelineEvent(
        patient_id=patient.id, handoff_id=handoff.id, event_type="handoff",
        description=f"Handoff recorded by {user.name} (completeness {handoff.completeness}%)"))

    nums = risk_svc.parse_vitals(entities["vitals"])
    if any(v is not None for v in nums.values()):
        db.add(models.Vitals(
            patient_id=patient.id, handoff_id=handoff.id,
            heart_rate=int(nums["heart_rate"]) if nums["heart_rate"] is not None else None,
            respiratory_rate=int(nums["respiratory_rate"]) if nums["respiratory_rate"] is not None else None,
            spo2=int(nums["spo2"]) if nums["spo2"] is not None else None,
            temperature_c=nums["temperature_c"],
            systolic=int(nums["systolic"]) if nums["systolic"] is not None else None,
            diastolic=int(nums["diastolic"]) if nums["diastolic"] is not None else None))
        db.add(models.TimelineEvent(patient_id=patient.id, handoff_id=handoff.id, event_type="vitals",
                                    description="Vitals recorded: " + ", ".join(
                                        f"{k.replace('_', ' ')} {v}" for k, v in entities["vitals"].items())))

    for m in entities["medications"]:
        db.add(models.Medication(patient_id=patient.id, handoff_id=handoff.id, name=m["name"],
                                 dose=m.get("dose", ""), route=m.get("route", ""), timing=m.get("timing", "")))
        db.add(models.TimelineEvent(patient_id=patient.id, handoff_id=handoff.id, event_type="medication",
                                    description="Medication: " + " ".join(
                                        filter(None, [m["name"], m.get("dose"), m.get("route"), m.get("timing")]))))

    for allergy in entities["allergies"]:
        if allergy.lower().startswith("no known"):
            continue
        if allergy.lower() not in (patient.allergies or "").lower():
            patient.allergies = (patient.allergies + ", " if patient.allergies else "") + allergy
            db.add(models.TimelineEvent(patient_id=patient.id, handoff_id=handoff.id, event_type="allergy",
                                        description=f"Allergy noted: {allergy}"))

    assessment = risk_svc.assess(nums, result.get("analysis_text", transcript))
    if assessment["level"] == "unknown":
        # Keep the patient's previous risk rather than overwriting it with "not assessed".
        db.add(models.TimelineEvent(
            patient_id=patient.id, handoff_id=handoff.id, event_type="risk",
            description="Risk not updated: no vital signs were detected in this handoff"))
    else:
        ra = models.RiskAssessment(patient_id=patient.id, score=assessment["score"], level=assessment["level"],
                                   explanation_json=json.dumps(assessment["explanation"]))
        db.add(ra)
        db.flush()
        handoff.risks.append(ra)
        if prev_risk is None or prev_risk.level != ra.level:
            before = prev_risk.level.upper() if prev_risk else "none"
            db.add(models.TimelineEvent(
                patient_id=patient.id, handoff_id=handoff.id, event_type="risk",
                description=f"Risk level {before} -> {ra.level.upper()} (score {ra.score})"))

    db.commit()
    db.refresh(handoff)
    return handoff
