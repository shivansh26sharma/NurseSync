import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

os.environ["DATABASE_URL"] = "sqlite://"
os.environ["UPLOAD_DIR"] = tempfile.mkdtemp(prefix="nursesync_test_")
os.environ["FRONTEND_DIR"] = "/nonexistent"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import database, models
from app.database import Base, get_db
from app.main import app
from app.security import hash_password
from app.services import stt

engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
TestingSession = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


@pytest.fixture()
def db():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    session = TestingSession()
    for name, email, pw, role in [("Sarah", "sarah@t.org", "nurse123", "nurse"),
                                  ("Dr W", "doc@t.org", "doctor123", "doctor"),
                                  ("Admin", "admin@t.org", "admin123", "admin")]:
        session.add(models.User(name=name, email=email, password_hash=hash_password(pw), role=role))
    icu = models.Ward(name="ICU")
    session.add(icu)
    session.flush()
    nurse = session.query(models.User).filter_by(role="nurse").one()
    nurse.wards = [icu]
    session.add(models.Patient(name="John Smith", date_of_birth=dt.date(1962, 3, 14), ward="ICU",
                               bed="4", doctor="Dr W", diagnosis="Pneumonia"))
    session.commit()
    yield session
    session.close()


@pytest.fixture()
def client(db):
    app.dependency_overrides[get_db] = lambda: db
    stt.set_transcriber(lambda path, lang: ("Patient in bed four. Oxygen saturation 96 percent, heart rate 88.", lang or "en", 0.99))
    with TestClient(app) as c:
        yield c
    stt.set_transcriber(None)
    app.dependency_overrides.clear()


def login(client, email, password):
    r = client.post("/api/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture()
def nurse(client):
    return login(client, "sarah@t.org", "nurse123")


@pytest.fixture()
def doctor(client):
    return login(client, "doc@t.org", "doctor123")


@pytest.fixture()
def admin(client):
    return login(client, "admin@t.org", "admin123")
