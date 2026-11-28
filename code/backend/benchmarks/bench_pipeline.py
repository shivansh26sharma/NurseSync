"""Latency of everything *after* transcription: SBAR + entity extraction, risk
scoring, and the full authenticated API call that saves a handoff to the
database (SQLite, in-memory). Speech-to-text is excluded here; see bench_stt.py.

    python benchmarks/bench_pipeline.py
"""
import datetime as dt
import json
import os
import platform
import statistics as st
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent))
os.environ["DATABASE_URL"] = "sqlite://"
os.environ["FRONTEND_DIR"] = "/nonexistent"

from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

from app import models  # noqa: E402
from app.database import Base, get_db  # noqa: E402
from app.main import app  # noqa: E402
from app.security import hash_password  # noqa: E402
from app.services import risk, sbar  # noqa: E402


def pct(xs, q):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(round(q * (len(xs) - 1))))]


def summary(ms):
    return {"n": len(ms), "mean_ms": round(st.mean(ms), 3), "p50_ms": round(pct(ms, .5), 3),
            "p95_ms": round(pct(ms, .95), 3), "max_ms": round(max(ms), 3)}


def main():
    texts = [h["transcript"] for h in json.loads((ROOT / "data" / "gold_handoffs.json").read_text())]
    texts += [h["transcript"] for h in json.loads((ROOT / "data" / "heldout_handoffs.json").read_text())]

    t_sbar, t_risk = [], []
    for _ in range(50):
        for t in texts:
            a = time.perf_counter(); out = sbar.summarise(t); t_sbar.append((time.perf_counter() - a) * 1000)
            nums = risk.parse_vitals(out["entities"]["vitals"])
            a = time.perf_counter(); risk.assess(nums, t); t_risk.append((time.perf_counter() - a) * 1000)

    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Session = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    Base.metadata.create_all(engine)
    db = Session()
    db.add(models.User(name="Bench", email="b@t.org", password_hash=hash_password("pw12345"), role="nurse"))
    db.add(models.Patient(name="Bench Patient", date_of_birth=dt.date(1970, 1, 1)))
    db.commit()
    app.dependency_overrides[get_db] = lambda: db
    t_api, t_login = [], []
    with TestClient(app) as c:
        a = time.perf_counter()
        tok = c.post("/api/auth/login", json={"email": "b@t.org", "password": "pw12345"}).json()["access_token"]
        t_login.append((time.perf_counter() - a) * 1000)
        h = {"Authorization": f"Bearer {tok}"}
        for i in range(10):
            for t in texts:
                a = time.perf_counter()
                r = c.post("/api/patients/1/handoffs", data={"transcript": t}, headers=h)
                t_api.append((time.perf_counter() - a) * 1000)
                assert r.status_code == 201
        a = time.perf_counter()
        for _ in range(20):
            c.get("/api/patients/1", headers=h)
        t_get = (time.perf_counter() - a) * 1000 / 20
        t_list = []
        for _ in range(50):
            a = time.perf_counter(); c.get("/api/patients/1/timeline", headers=h); t_list.append((time.perf_counter() - a) * 1000)
    res = {
        "environment": {"python": platform.python_version(), "platform": platform.platform(),
                        "processor": platform.processor() or platform.machine(), "cpu_count": os.cpu_count(),
                        "database": "SQLite in-memory", "measured_on": dt.date.today().isoformat()},
        "transcripts": len(texts),
        "sbar_and_entities": summary(t_sbar),
        "risk_score": summary(t_risk),
        "login_one_call_ms": round(t_login[0], 1),
        "save_handoff_api": summary(t_api),
        "get_patient_detail_mean_ms": round(t_get, 2),
        "get_timeline": summary(t_list),
    }
    (ROOT / "results" / "pipeline.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
