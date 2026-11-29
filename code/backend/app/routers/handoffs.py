import datetime as dt
import uuid
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .. import models, serializers
from ..config import settings
from ..database import get_db
from ..deps import can_view_patient, get_current_user, require_roles
from ..schemas import SummariseIn
from ..services import audit
from ..services import llm, pipeline, sbar as sbar_svc, stt

router = APIRouter(prefix="/api", tags=["handoffs"])

MAX_AUDIO_BYTES = 25 * 1024 * 1024


@router.post("/transcribe")
async def transcribe(audio: UploadFile = File(...), language: Optional[str] = Form(None),
                     _: models.User = Depends(require_roles("nurse", "admin"))):
    """Preview step: transcribe a clip and summarise it, without saving a handoff."""
    data = await audio.read()
    if not data:
        raise HTTPException(400, "The uploaded audio is empty")
    if len(data) > MAX_AUDIO_BYTES:
        raise HTTPException(413, "Audio file is too large")
    settings.upload_dir.mkdir(parents=True, exist_ok=True)
    safe = "".join(c for c in (audio.filename or "clip.webm") if c.isalnum() or c in "._-")[:60] or "clip.webm"
    name = f"{uuid.uuid4()}_{safe}"
    path = settings.upload_dir / name
    path.write_bytes(data)
    try:
        text, lang, prob = stt.transcribe_file(str(path), language or None)
    except Exception as exc:
        raise HTTPException(500, f"Transcription failed: {exc}") from exc
    text = text or ""
    return {"transcript": text or "(no speech detected)", "detected_language": lang,
            "language_probability": prob, "recording_file": name,
            "summary": sbar_svc.summarise(text)}


@router.post("/summarise")
def summarise(body: SummariseIn, _: models.User = Depends(get_current_user)):
    return sbar_svc.summarise(body.transcript)


@router.get("/ai-summary/status")
def ai_status(_: models.User = Depends(get_current_user)):
    return {"enabled": llm.is_enabled(), "model": settings.llm_model if llm.is_enabled() else None}


@router.post("/ai-summary")
def ai_summary(body: SummariseIn, _: models.User = Depends(require_roles("nurse", "admin"))):
    """Optional: draft a short narrative summary with a local language model.

    The draft is only a suggestion; the nurse edits it before it is saved.
    """
    if not llm.is_enabled():
        raise HTTPException(503, "The language model is not enabled on this server")
    if not body.transcript.strip():
        raise HTTPException(422, "Transcript is empty")
    try:
        return llm.generate_summary(body.transcript)
    except llm.LLMUnavailable as exc:
        raise HTTPException(503, str(exc)) from exc


@router.post("/patients/{patient_id}/handoffs", status_code=201)
def create_handoff(patient_id: int, transcript: str = Form(...), language: str = Form(""),
                   recording_file: Optional[str] = Form(None), ai_summary: str = Form(""),
                   ai_model: str = Form(""), db: Session = Depends(get_db),
                   user: models.User = Depends(require_roles("nurse", "admin"))):
    patient = db.get(models.Patient, patient_id)
    if patient is None or not can_view_patient(user, patient):     # a nurse can only record for her own wards
        raise HTTPException(404, "Patient not found")
    if not transcript.strip():
        raise HTTPException(422, "Transcript is empty")
    if recording_file and pipeline.resolve_recording(recording_file) is None:
        raise HTTPException(422, "Unknown recording")
    handoff = pipeline.process_handoff(db, patient, user, transcript, language, recording_file,
                                       ai_summary[:4000], ai_model[:80])
    audit.record(db, user, "handoff.create", patient.name, f"handoff {handoff.id}, {'with audio' if recording_file else 'text only'}")
    return serializers.handoff_out(handoff)


@router.get("/handoffs/{handoff_id}")
def get_handoff(handoff_id: int, db: Session = Depends(get_db), user: models.User = Depends(get_current_user)):
    h = db.get(models.Handoff, handoff_id)
    if h is None or not can_view_patient(user, h.patient):
        raise HTTPException(404, "Handoff not found")
    return serializers.handoff_out(h)


@router.get("/handoffs/{handoff_id}/audio")
def get_audio(handoff_id: int, db: Session = Depends(get_db), user: models.User = Depends(get_current_user)):
    h = db.get(models.Handoff, handoff_id)
    if h is None or h.audio is None or not can_view_patient(user, h.patient):
        raise HTTPException(404, "No audio for this handoff")
    path = pipeline.resolve_recording(h.audio.file_name)
    if path is None:
        raise HTTPException(404, "Audio file is missing from storage")
    audit.record(db, user, "audio.play", h.patient.name, f"handoff {h.id}")
    return FileResponse(path, media_type=pipeline.sniff_audio_type(path))


@router.get("/dashboard")
def dashboard(db: Session = Depends(get_db), user: models.User = Depends(get_current_user)):
    patients = [p for p in db.scalars(select(models.Patient)).all() if can_view_patient(user, p)]
    visible = [p.id for p in patients]
    cutoff = dt.datetime.now(dt.timezone.utc).replace(tzinfo=None) - dt.timedelta(hours=settings.pending_hours)
    pending = high = 0
    for p in patients:
        lh = serializers.latest_handoff(db, p.id)
        if lh is None or lh.created_at < cutoff:
            pending += 1
        r = serializers.latest_risk(db, p.id)
        if r and r.level == "high":
            high += 1
    start = dt.datetime.now(dt.timezone.utc).replace(tzinfo=None).replace(hour=0, minute=0, second=0, microsecond=0)
    today = db.scalar(select(func.count(models.Handoff.id)).where(models.Handoff.created_at >= start,
                                                                  models.Handoff.patient_id.in_(visible))) or 0
    recent = db.scalars(select(models.Handoff).where(models.Handoff.patient_id.in_(visible)).order_by(models.Handoff.created_at.desc(), models.Handoff.id.desc()).limit(5)).all()
    return {"patients": len(patients), "critical": high, "pending_handoffs": pending, "handoffs_today": today,
            "pending_window_hours": settings.pending_hours,
            "recent": [dict(serializers.handoff_out(h), patient_name=h.patient.name) for h in recent]}
