"""Create demo users and patients:  python -m app.seed

Demo credentials (change before any real use):
  nurse   sarah@hospital.org      nurse123    (also meera@, daniel@, kavita@hospital.org, same password)
  doctor  williams@hospital.org   doctor123   (also patel@, chen@, sharma@hospital.org, same password)
  admin   admin@hospital.org      admin123

  python -m app.seed            add the demo users and patients that are missing
  python -m app.seed --reset    wipe ALL data (handoffs, timeline, recordings) and reload a clean demo
  python -m app.seed --demo     seed, then load two example handoffs
"""
import datetime as dt

from sqlalchemy import select

from .database import SessionLocal, init_db
from .models import Patient, TimelineEvent, User, Ward
from .security import hash_password

USERS = [
    ("Sarah R.", "sarah@hospital.org", "nurse123", "nurse"),
    ("Meera Iyer", "meera@hospital.org", "nurse123", "nurse"),
    ("Daniel Okafor", "daniel@hospital.org", "nurse123", "nurse"),
    ("Kavita Singh", "kavita@hospital.org", "nurse123", "nurse"),
    ("Dr. Williams", "williams@hospital.org", "doctor123", "doctor"),
    ("Dr. Patel", "patel@hospital.org", "doctor123", "doctor"),
    ("Dr. Chen", "chen@hospital.org", "doctor123", "doctor"),
    ("Dr. Sharma", "sharma@hospital.org", "doctor123", "doctor"),
    ("Admin", "admin@hospital.org", "admin123", "admin"),
]
D = dt.date
PATIENTS = [  # each patient is assigned to one of the four doctors above (matched by name)
    dict(name="John Smith", date_of_birth=D(1962, 3, 14), ward="ICU", bed="4", doctor="Dr. Williams", diagnosis="Pneumonia", allergies=""),
    dict(name="Robert Johnson", date_of_birth=D(1949, 12, 2), ward="ICU", bed="6", doctor="Dr. Williams", diagnosis="COPD exacerbation", allergies=""),
    dict(name="David Miller", date_of_birth=D(1971, 8, 11), ward="Ward 4", bed="5", doctor="Dr. Williams", diagnosis="Sepsis, under observation", allergies=""),
    dict(name="Emily Brown", date_of_birth=D(1981, 7, 2), ward="Ward 3", bed="12", doctor="Dr. Patel", diagnosis="Post-op recovery (appendectomy)", allergies=""),
    dict(name="Priya Nair", date_of_birth=D(1990, 1, 30), ward="Ward 3", bed="14", doctor="Dr. Patel", diagnosis="Diabetic ketoacidosis", allergies=""),
    dict(name="Anjali Mehta", date_of_birth=D(1995, 6, 27), ward="Ward 2", bed="8", doctor="Dr. Patel", diagnosis="Acute asthma", allergies=""),
    dict(name="Michael Lee", date_of_birth=D(1968, 11, 23), ward="Ward 5", bed="7", doctor="Dr. Chen", diagnosis="Chest pain, observation", allergies=""),
    dict(name="Aisha Khan", date_of_birth=D(1975, 9, 18), ward="Ward 5", bed="9", doctor="Dr. Chen", diagnosis="Urinary tract infection", allergies=""),
    dict(name="Karan Singh", date_of_birth=D(1988, 4, 5), ward="Ward 6", bed="2", doctor="Dr. Chen", diagnosis="Femur fracture, post-op", allergies=""),
    dict(name="Ramesh Chandra", date_of_birth=D(1958, 2, 16), ward="Ward 4", bed="9", doctor="Dr. Sharma", diagnosis="Heart failure", allergies=""),
    dict(name="Sunita Verma", date_of_birth=D(1983, 4, 21), ward="Ward 2", bed="3", doctor="Dr. Sharma", diagnosis="Post-op cholecystectomy", allergies=""),
    dict(name="Mohan Lal", date_of_birth=D(1955, 10, 9), ward="Ward 4", bed="11", doctor="Dr. Sharma", diagnosis="Diabetes with foot infection", allergies=""),
]


# nurses are assigned to wards (a nurse sees and records handoffs for the patients on those wards)
NURSE_WARDS = {
    "sarah@hospital.org": ["ICU", "Ward 3"],
    "meera@hospital.org": ["Ward 2", "Ward 4"],
    "daniel@hospital.org": ["Ward 5", "Ward 6"],
    "kavita@hospital.org": ["ICU", "Ward 4"],
}


def seed() -> None:
    init_db()
    with SessionLocal() as db:
        for name, email, pw, role in USERS:
            if not db.scalars(select(User).where(User.email == email)).first():
                db.add(User(name=name, email=email, password_hash=hash_password(pw), role=role))
        db.flush()
        for ward in sorted({p["ward"] for p in PATIENTS}):
            if not db.scalars(select(Ward).where(Ward.name == ward)).first():
                db.add(Ward(name=ward))
        db.flush()
        for email, ward_names in NURSE_WARDS.items():
            nurse = db.scalars(select(User).where(User.email == email)).first()
            if nurse is not None and not nurse.wards:
                nurse.wards = [db.scalars(select(Ward).where(Ward.name == w)).one() for w in ward_names]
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
        for name, text in DEMO_HANDOFFS.items():
            p = db.scalars(select(Patient).where(Patient.name == name)).first()
            nurse = next((n for n in db.scalars(select(User).where(User.role == "nurse")) if any(w.name == p.ward for w in n.wards)), None) if p else None
            if p and nurse and not p.handoffs:
                process_handoff(db, p, nurse, text, "en")
    print("Loaded demo handoffs.")


def reset() -> None:
    """Delete every row and every saved recording, then reload the clean demo users and patients."""
    from .config import settings
    from .database import Base, engine
    Base.metadata.drop_all(bind=engine)
    removed = 0
    if settings.upload_dir.exists():
        for f in settings.upload_dir.iterdir():
            if f.is_file():
                f.unlink()
                removed += 1
    seed()
    print(f"Reset complete: all handoffs cleared, {removed} recordings deleted, {len(USERS)} users, {len({x['ward'] for x in PATIENTS})} wards and {len(PATIENTS)} patients loaded.")


if __name__ == "__main__":
    import sys
    if "--reset" in sys.argv:
        reset()
    elif "--demo" in sys.argv:
        seed_demo_handoffs()
    else:
        seed()
