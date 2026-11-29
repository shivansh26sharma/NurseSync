"""Turn ORM objects into JSON-ready dicts."""
from __future__ import annotations

from typing import Optional

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from . import models
from .services import risk as risk_svc


def iso(d) -> Optional[str]:
    return d.isoformat(timespec="seconds") if d else None


def latest_risk(db: Session, patient_id: int) -> Optional[models.RiskAssessment]:
    return db.scalars(select(models.RiskAssessment).where(models.RiskAssessment.patient_id == patient_id)
                      .order_by(models.RiskAssessment.created_at.desc(), models.RiskAssessment.id.desc())).first()


def latest_handoff(db: Session, patient_id: int) -> Optional[models.Handoff]:
    return db.scalars(select(models.Handoff).where(models.Handoff.patient_id == patient_id)
                      .order_by(models.Handoff.created_at.desc(), models.Handoff.id.desc())).first()


def risk_out(r: Optional[models.RiskAssessment]) -> Optional[dict]:
    if r is None:
        return None
    return {"id": r.id, "score": r.score, "level": r.level, "label": risk_svc.LEVEL_LABEL[r.level],
            "explanation": r.explanation, "created_at": iso(r.created_at)}


def ward_nurses(db: Session, ward_name: str) -> list:
    w = db.scalars(select(models.Ward).where(func.lower(models.Ward.name) == (ward_name or "").strip().lower())).first()
    return sorted(n.name for n in w.nurses) if w else []


def patient_out(db: Session, p: models.Patient, detail: bool = False) -> dict:
    r = latest_risk(db, p.id)
    lh = latest_handoff(db, p.id)
    out = {
        "id": p.id, "name": p.name, "age": p.age, "date_of_birth": p.date_of_birth.isoformat(),
        "ward": p.ward, "bed": p.bed, "doctor": p.doctor, "nurses": ward_nurses(db, p.ward), "diagnosis": p.diagnosis,
        "allergies": p.allergies, "risk": risk_out(r) if r else None,
        "risk_level": r.level if r else None,
        "risk_label": risk_svc.LEVEL_LABEL[r.level if r else None],
        "last_handoff_at": iso(lh.created_at) if lh else None,
    }
    if detail:
        v = db.scalars(select(models.Vitals).where(models.Vitals.patient_id == p.id)
                       .order_by(models.Vitals.recorded_at.desc(), models.Vitals.id.desc())).first()
        out["latest_vitals"] = vitals_out(v) if v else None
        out["latest_handoff"] = handoff_out(lh) if lh else None
    return out


def vitals_out(v: models.Vitals) -> dict:
    return {"id": v.id, "heart_rate": v.heart_rate, "respiratory_rate": v.respiratory_rate, "spo2": v.spo2,
            "temperature_c": v.temperature_c, "systolic": v.systolic, "diastolic": v.diastolic,
            "recorded_at": iso(v.recorded_at), "handoff_id": v.handoff_id}


def medication_out(m: models.Medication) -> dict:
    return {"id": m.id, "name": m.name, "dose": m.dose, "route": m.route, "timing": m.timing,
            "recorded_at": iso(m.recorded_at), "handoff_id": m.handoff_id}


def timeline_out(t: models.TimelineEvent) -> dict:
    return {"id": t.id, "event_type": t.event_type, "description": t.description,
            "created_at": iso(t.created_at), "handoff_id": t.handoff_id}


def handoff_out(h: models.Handoff) -> dict:
    r = max(h.risks, key=lambda x: x.id) if h.risks else None
    return {"id": h.id, "patient_id": h.patient_id, "author": h.author.name if h.author else None,
            "transcript": h.transcript, "language": h.language, "sbar": h.sbar, "narrative": h.narrative,
            "ai_summary": h.ai_summary or "", "ai_model": h.ai_model or "",
            "completeness": h.completeness, "created_at": iso(h.created_at),
            "has_audio": h.audio is not None, "risk": risk_out(r)}
