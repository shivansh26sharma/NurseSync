"""Admin view and management of who looks after whom: doctor per patient, nurses per ward."""
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .. import models
from ..database import get_db
from ..deps import require_roles
from ..services import audit

router = APIRouter(prefix="/api/admin", tags=["admin"], dependencies=[Depends(require_roles("admin"))])


class NurseWards(BaseModel):
    wards: List[str]


class PatientAssignment(BaseModel):
    doctor: Optional[str] = None
    ward: Optional[str] = None


def _ward(db: Session, name: str) -> Optional[models.Ward]:
    return db.scalars(select(models.Ward).where(func.lower(models.Ward.name) == name.strip().lower())).first()


@router.get("/assignments")
def assignments(db: Session = Depends(get_db)):
    wards = db.scalars(select(models.Ward).order_by(models.Ward.name)).all()
    patients = db.scalars(select(models.Patient).order_by(models.Patient.ward, models.Patient.bed, models.Patient.name)).all()
    by_ward = {}
    for p in patients:
        by_ward.setdefault(p.ward.strip().lower(), []).append(p)
    nurses_by_ward = {w.name.strip().lower(): sorted(n.name for n in w.nurses) for w in wards}
    doctors = db.scalars(select(models.User).where(models.User.role == "doctor").order_by(models.User.name)).all()
    nurses = db.scalars(select(models.User).where(models.User.role == "nurse").order_by(models.User.name)).all()
    return {
        "wards": [{"id": w.id, "name": w.name, "nurses": nurses_by_ward[w.name.strip().lower()],
                   "patients": [p.name for p in by_ward.get(w.name.strip().lower(), [])]} for w in wards],
        "patients": [{"id": p.id, "name": p.name, "ward": p.ward, "bed": p.bed, "diagnosis": p.diagnosis, "doctor": p.doctor,
                      "nurses": nurses_by_ward.get(p.ward.strip().lower(), [])} for p in patients],
        "doctors": [{"id": d.id, "name": d.name, "email": d.email,
                     "patients": [p.name for p in patients if (p.doctor or "").strip().lower() == d.name.strip().lower()]} for d in doctors],
        "nurses": [{"id": n.id, "name": n.name, "email": n.email, "wards": sorted(w.name for w in n.wards),
                    "patients": [p.name for w in n.wards for p in by_ward.get(w.name.strip().lower(), [])]} for n in nurses],
    }


@router.put("/nurses/{user_id}/wards")
def set_nurse_wards(user_id: int, body: NurseWards, db: Session = Depends(get_db),
                    actor: models.User = Depends(require_roles("admin"))):
    nurse = db.get(models.User, user_id)
    if nurse is None or nurse.role != "nurse":
        raise HTTPException(404, "Nurse not found")
    found = []
    for name in body.wards:
        w = _ward(db, name)
        if w is None:
            raise HTTPException(422, f"Unknown ward: {name}")
        if w not in found:
            found.append(w)
    nurse.wards = found
    db.commit()
    audit.record(db, actor, "nurse.wards", nurse.name, ", ".join(w.name for w in found) or "no wards")
    return {"id": nurse.id, "name": nurse.name, "wards": sorted(w.name for w in nurse.wards)}


@router.patch("/patients/{patient_id}")
def assign_patient(patient_id: int, body: PatientAssignment, db: Session = Depends(get_db),
                   actor: models.User = Depends(require_roles("admin"))):
    p = db.get(models.Patient, patient_id)
    if p is None:
        raise HTTPException(404, "Patient not found")
    if body.doctor is not None:
        doc = db.scalars(select(models.User).where(models.User.role == "doctor", func.lower(models.User.name) == body.doctor.strip().lower())).first()
        if doc is None:
            raise HTTPException(422, f"Unknown doctor: {body.doctor}")
        p.doctor = doc.name
    if body.ward is not None:
        w = _ward(db, body.ward)
        if w is None:
            raise HTTPException(422, f"Unknown ward: {body.ward}")
        p.ward = w.name
    db.commit()
    audit.record(db, actor, "patient.assign", p.name, f"doctor {p.doctor}, ward {p.ward}")
    return {"id": p.id, "name": p.name, "ward": p.ward, "doctor": p.doctor}


@router.get("/audit")
def audit_log(limit: int = 200, action: str = "", db: Session = Depends(get_db)):
    q = select(models.AuditLog).order_by(models.AuditLog.id.desc()).limit(max(1, min(limit, 1000)))
    if action:
        q = q.where(models.AuditLog.action == action)
    rows = db.scalars(q).all()
    return [{"id": r.id, "time": r.created_at.isoformat(), "user": r.user_name, "role": r.role,
             "action": r.action, "target": r.target, "detail": r.detail} for r in rows]
