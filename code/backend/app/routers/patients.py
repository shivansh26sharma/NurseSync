from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import models, serializers
from ..database import get_db
from ..deps import get_current_user, require_roles
from ..schemas import PatientCreate
from ..services import assistant

router = APIRouter(prefix="/api/patients", tags=["patients"], dependencies=[Depends(get_current_user)])


def _get_patient(db: Session, patient_id: int) -> models.Patient:
    p = db.get(models.Patient, patient_id)
    if p is None:
        raise HTTPException(404, "Patient not found")
    return p


@router.get("")
def list_patients(q: str = "", db: Session = Depends(get_db)):
    stmt = select(models.Patient).order_by(models.Patient.name)
    if q:
        stmt = stmt.where(models.Patient.name.ilike(f"%{q}%"))
    return [serializers.patient_out(db, p) for p in db.scalars(stmt)]


@router.post("", status_code=201)
def create_patient(body: PatientCreate, db: Session = Depends(get_db),
                   _: models.User = Depends(require_roles("admin", "doctor"))):
    p = models.Patient(**body.model_dump())
    db.add(p)
    db.flush()
    db.add(models.TimelineEvent(patient_id=p.id, event_type="admission", description=f"Admitted: {p.diagnosis or 'no diagnosis recorded'}"))
    db.commit()
    return serializers.patient_out(db, p, detail=True)


@router.get("/{patient_id}")
def get_patient(patient_id: int, db: Session = Depends(get_db)):
    return serializers.patient_out(db, _get_patient(db, patient_id), detail=True)


@router.get("/{patient_id}/timeline")
def timeline(patient_id: int, db: Session = Depends(get_db)):
    _get_patient(db, patient_id)
    rows = db.scalars(select(models.TimelineEvent).where(models.TimelineEvent.patient_id == patient_id)
                      .order_by(models.TimelineEvent.created_at.desc(), models.TimelineEvent.id.desc()))
    return [serializers.timeline_out(t) for t in rows]


@router.get("/{patient_id}/handoffs")
def handoffs(patient_id: int, db: Session = Depends(get_db)):
    _get_patient(db, patient_id)
    rows = db.scalars(select(models.Handoff).where(models.Handoff.patient_id == patient_id)
                      .order_by(models.Handoff.created_at.desc(), models.Handoff.id.desc()))
    return [serializers.handoff_out(h) for h in rows]


@router.get("/{patient_id}/vitals")
def vitals(patient_id: int, db: Session = Depends(get_db)):
    _get_patient(db, patient_id)
    rows = db.scalars(select(models.Vitals).where(models.Vitals.patient_id == patient_id)
                      .order_by(models.Vitals.recorded_at.desc(), models.Vitals.id.desc()))
    return [serializers.vitals_out(v) for v in rows]


@router.get("/{patient_id}/medications")
def medications(patient_id: int, db: Session = Depends(get_db)):
    _get_patient(db, patient_id)
    rows = db.scalars(select(models.Medication).where(models.Medication.patient_id == patient_id)
                      .order_by(models.Medication.recorded_at.desc(), models.Medication.id.desc()))
    return [serializers.medication_out(m) for m in rows]


@router.get("/{patient_id}/ask")
def ask(patient_id: int, q: str = Query(min_length=2, max_length=300), db: Session = Depends(get_db)):
    p = _get_patient(db, patient_id)
    low = q.lower()
    if "allerg" in low:
        text = p.allergies or "No allergies are recorded for this patient."
        return {"answer": f"Allergies: {text}", "sources": [], "method": "structured"}
    if any(w in low for w in ("medication", "medicine", "drug", "dose", "given", "antibiotic")):
        meds = serializers_meds(db, patient_id)
        if meds:
            return {"answer": "Medications mentioned in handoffs: " + "; ".join(meds), "sources": [], "method": "structured"}
    handoffs_ = db.scalars(select(models.Handoff).where(models.Handoff.patient_id == patient_id)).all()
    hits = assistant.rank_sentences(q, assistant.sentences_from_handoffs(handoffs_))
    if not hits:
        return {"answer": "I could not find anything about that in this patient's handoffs.", "sources": [], "method": "retrieval"}
    return {"answer": " ".join(h["text"] for h in hits), "sources": hits, "method": "retrieval"}


def serializers_meds(db: Session, patient_id: int):
    rows = db.scalars(select(models.Medication).where(models.Medication.patient_id == patient_id)
                      .order_by(models.Medication.recorded_at.desc(), models.Medication.id.desc()))
    seen, out = set(), []
    for m in rows:
        key = m.name.lower()
        if key in seen:
            continue
        seen.add(key)
        out.append(" ".join(filter(None, [m.name, m.dose, m.route, m.timing])))
    return out
