"""Create demo users and patients:  python -m app.seed

Demo credentials (change before any real use):
  nurse   sarah@hospital.org      nurse123
  doctor  williams@hospital.org   doctor123
  admin   admin@hospital.org      admin123
"""
import datetime as dt

from sqlalchemy import select

from .database import Base, SessionLocal, engine
from .models import Patient, TimelineEvent, User
from .security import hash_password

USERS = [
    ("Sarah R.", "sarah@hospital.org", "nurse123", "nurse"),
    ("Dr. Williams", "williams@hospital.org", "doctor123", "doctor"),
    ("Admin", "admin@hospital.org", "admin123", "admin"),
]
PATIENTS = [
    dict(name="John Smith", date_of_birth=dt.date(1962, 3, 14), ward="ICU", bed="4", doctor="Dr. Williams", diagnosis="Pneumonia", allergies=""),
    dict(name="Emily Brown", date_of_birth=dt.date(1981, 7, 2), ward="Ward 3", bed="12", doctor="Dr. Patel", diagnosis="Post-op recovery", allergies=""),
    dict(name="Michael Lee", date_of_birth=dt.date(1968, 11, 23), ward="Ward 5", bed="7", doctor="Dr. Chen", diagnosis="Observation", allergies=""),
]


def seed() -> None:
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        for name, email, pw, role in USERS:
            if not db.scalars(select(User).where(User.email == email)).first():
                db.add(User(name=name, email=email, password_hash=hash_password(pw), role=role))
        for data in PATIENTS:
            if not db.scalars(select(Patient).where(Patient.name == data["name"])).first():
                p = Patient(**data)
                db.add(p)
                db.flush()
                db.add(TimelineEvent(patient_id=p.id, event_type="admission", description=f"Admitted: {p.diagnosis}"))
        db.commit()
    print("Seeded demo users and patients.")




DEMO_HANDOFFS = {
    "John Smith": "Patient in bed four, admitted with pneumonia. History of COPD. Allergic to penicillin. Heart rate 112, respiratory rate 24, oxygen saturation 91 percent on oxygen, blood pressure 104 over 66, temperature 38.4. He is deteriorating overnight. Continue ceftriaxone 2 g IV once a day. Please monitor closely and call the doctor if sats drop below 90.",
    "Emily Brown": "Patient in bed twelve, post-op day two after appendectomy. No known drug allergies. Heart rate 78, blood pressure 120 over 78, oxygen saturation 98 percent, temperature 36.8. Pain well controlled. Continue paracetamol 1 g orally every six hours. Encourage mobilisation.",
}


def seed_demo_handoffs() -> None:
    """Load two example handoffs so the dashboard is not empty:  python -m app.seed --demo"""
    from .services.pipeline import process_handoff
    seed()
    with SessionLocal() as db:
        nurse = db.scalars(select(User).where(User.role == "nurse")).first()
        for name, text in DEMO_HANDOFFS.items():
            p = db.scalars(select(Patient).where(Patient.name == name)).first()
            if p and not p.handoffs:
                process_handoff(db, p, nurse, text, "en")
    print("Loaded demo handoffs.")


if __name__ == "__main__":
    import sys
    seed_demo_handoffs() if "--demo" in sys.argv else seed()
