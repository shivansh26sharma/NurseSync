"""Relational schema: the eight entities from the project's ER diagram.

User, Patient, Handoff, AudioRecording, Vitals, Medication, TimelineEvent and
RiskAssessment. `handoff_risk` is the many-to-many "Triggers" relationship
between handoffs and risk assessments.
"""
from __future__ import annotations

import datetime as dt
import json
from typing import List, Optional

from sqlalchemy import Column, DateTime, Float, ForeignKey, Integer, String, Table, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


def utcnow() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)


handoff_risk = Table(
    "handoff_risk",
    Base.metadata,
    Column("handoff_id", ForeignKey("handoffs.id", ondelete="CASCADE"), primary_key=True),
    Column("risk_id", ForeignKey("risk_assessments.id", ondelete="CASCADE"), primary_key=True),
)


nurse_wards = Table(
    "nurse_wards",
    Base.metadata,
    Column("user_id", ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
    Column("ward_id", ForeignKey("wards.id", ondelete="CASCADE"), primary_key=True),
)


class Ward(Base):
    """A hospital ward. Patients belong to a ward by name; nurses are assigned to wards."""
    __tablename__ = "wards"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(60), unique=True, index=True)

    nurses: Mapped[List["User"]] = relationship(secondary=nurse_wards, back_populates="wards")


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    email: Mapped[str] = mapped_column(String(200), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(300))
    role: Mapped[str] = mapped_column(String(20), default="nurse")  # nurse | doctor | admin
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=utcnow)

    handoffs: Mapped[List["Handoff"]] = relationship(back_populates="author")
    wards: Mapped[List["Ward"]] = relationship(secondary=nurse_wards, back_populates="nurses")


class Patient(Base):
    __tablename__ = "patients"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120), index=True)
    date_of_birth: Mapped[dt.date] = mapped_column()
    ward: Mapped[str] = mapped_column(String(60), default="")
    bed: Mapped[str] = mapped_column(String(20), default="")
    doctor: Mapped[str] = mapped_column(String(120), default="")
    diagnosis: Mapped[str] = mapped_column(String(200), default="")
    allergies: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=utcnow)

    handoffs: Mapped[List["Handoff"]] = relationship(back_populates="patient", cascade="all, delete-orphan")
    vitals: Mapped[List["Vitals"]] = relationship(back_populates="patient", cascade="all, delete-orphan")
    medications: Mapped[List["Medication"]] = relationship(back_populates="patient", cascade="all, delete-orphan")
    timeline: Mapped[List["TimelineEvent"]] = relationship(back_populates="patient", cascade="all, delete-orphan")
    risks: Mapped[List["RiskAssessment"]] = relationship(back_populates="patient", cascade="all, delete-orphan")

    @property
    def age(self) -> int:
        today = dt.date.today()
        b = self.date_of_birth
        return today.year - b.year - ((today.month, today.day) < (b.month, b.day))


class Handoff(Base):
    __tablename__ = "handoffs"
    id: Mapped[int] = mapped_column(primary_key=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("patients.id", ondelete="CASCADE"), index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    transcript: Mapped[str] = mapped_column(Text)
    language: Mapped[str] = mapped_column(String(10), default="")
    sbar_json: Mapped[str] = mapped_column(Text, default="{}")
    narrative: Mapped[str] = mapped_column(Text, default="")
    ai_summary: Mapped[str] = mapped_column(Text, default="")  # nurse-reviewed LLM summary, optional
    ai_model: Mapped[str] = mapped_column(String(80), default="")
    completeness: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=utcnow, index=True)

    patient: Mapped[Patient] = relationship(back_populates="handoffs")
    author: Mapped[User] = relationship(back_populates="handoffs")
    audio: Mapped[Optional["AudioRecording"]] = relationship(back_populates="handoff", uselist=False, cascade="all, delete-orphan")
    risks: Mapped[List["RiskAssessment"]] = relationship(secondary=handoff_risk, back_populates="handoffs")

    @property
    def sbar(self) -> dict:
        return json.loads(self.sbar_json or "{}")


class AudioRecording(Base):
    __tablename__ = "audio_recordings"
    id: Mapped[int] = mapped_column(primary_key=True)
    handoff_id: Mapped[int] = mapped_column(ForeignKey("handoffs.id", ondelete="CASCADE"), unique=True)
    file_name: Mapped[str] = mapped_column(String(200))
    size_bytes: Mapped[int] = mapped_column(Integer, default=0)
    content_type: Mapped[str] = mapped_column(String(80), default="")
    recorded_at: Mapped[dt.datetime] = mapped_column(DateTime, default=utcnow)

    handoff: Mapped[Handoff] = relationship(back_populates="audio")


class Vitals(Base):
    __tablename__ = "vitals"
    id: Mapped[int] = mapped_column(primary_key=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("patients.id", ondelete="CASCADE"), index=True)
    handoff_id: Mapped[Optional[int]] = mapped_column(ForeignKey("handoffs.id", ondelete="SET NULL"))
    heart_rate: Mapped[Optional[int]] = mapped_column(Integer)
    respiratory_rate: Mapped[Optional[int]] = mapped_column(Integer)
    spo2: Mapped[Optional[int]] = mapped_column(Integer)
    temperature_c: Mapped[Optional[float]] = mapped_column(Float)
    systolic: Mapped[Optional[int]] = mapped_column(Integer)
    diastolic: Mapped[Optional[int]] = mapped_column(Integer)
    recorded_at: Mapped[dt.datetime] = mapped_column(DateTime, default=utcnow, index=True)

    patient: Mapped[Patient] = relationship(back_populates="vitals")


class Medication(Base):
    __tablename__ = "medications"
    id: Mapped[int] = mapped_column(primary_key=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("patients.id", ondelete="CASCADE"), index=True)
    handoff_id: Mapped[Optional[int]] = mapped_column(ForeignKey("handoffs.id", ondelete="SET NULL"))
    name: Mapped[str] = mapped_column(String(120))
    dose: Mapped[str] = mapped_column(String(60), default="")
    route: Mapped[str] = mapped_column(String(30), default="")
    timing: Mapped[str] = mapped_column(String(60), default="")
    recorded_at: Mapped[dt.datetime] = mapped_column(DateTime, default=utcnow)

    patient: Mapped[Patient] = relationship(back_populates="medications")


class TimelineEvent(Base):
    __tablename__ = "timeline_events"
    id: Mapped[int] = mapped_column(primary_key=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("patients.id", ondelete="CASCADE"), index=True)
    handoff_id: Mapped[Optional[int]] = mapped_column(ForeignKey("handoffs.id", ondelete="SET NULL"))
    event_type: Mapped[str] = mapped_column(String(40))   # handoff | vitals | medication | risk | admission
    description: Mapped[str] = mapped_column(Text)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=utcnow, index=True)

    patient: Mapped[Patient] = relationship(back_populates="timeline")


class RiskAssessment(Base):
    __tablename__ = "risk_assessments"
    id: Mapped[int] = mapped_column(primary_key=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("patients.id", ondelete="CASCADE"), index=True)
    score: Mapped[int] = mapped_column(Integer)
    level: Mapped[str] = mapped_column(String(10))   # low | medium | high
    explanation_json: Mapped[str] = mapped_column(Text, default="[]")
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=utcnow, index=True)

    patient: Mapped[Patient] = relationship(back_populates="risks")
    handoffs: Mapped[List[Handoff]] = relationship(secondary=handoff_risk, back_populates="risks")

    @property
    def explanation(self) -> list:
        return json.loads(self.explanation_json or "[]")


class AuditLog(Base):
    """Append-only record of security-relevant actions: who did what, to what, and when."""
    __tablename__ = "audit_log"
    id: Mapped[int] = mapped_column(primary_key=True)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=utcnow, index=True)
    user_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    user_name: Mapped[str] = mapped_column(String(120), default="")
    role: Mapped[str] = mapped_column(String(20), default="")
    action: Mapped[str] = mapped_column(String(40), index=True)
    target: Mapped[str] = mapped_column(String(120), default="")
    detail: Mapped[str] = mapped_column(String(300), default="")
