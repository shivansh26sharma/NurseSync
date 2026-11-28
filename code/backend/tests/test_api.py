"""API tests: authentication, role-based access, the handoff pipeline."""
from .conftest import login

NOTE = ("Patient in bed four. Allergic to penicillin. Heart rate 118, oxygen saturation 90 percent, "
        "blood pressure 95 over 60, temperature 38.6. She is deteriorating. "
        "Give ceftriaxone 1 g IV at 10 pm. Please monitor closely and call the doctor if worse.")


def test_login_success_and_failure(client, db):
    ok = client.post("/api/auth/login", json={"email": "sarah@t.org", "password": "nurse123"})
    assert ok.status_code == 200 and ok.json()["user"]["role"] == "nurse"
    bad = client.post("/api/auth/login", json={"email": "sarah@t.org", "password": "wrong"})
    assert bad.status_code == 401


def test_protected_routes_require_token(client):
    assert client.get("/api/patients").status_code == 401
    assert client.get("/api/patients", headers={"Authorization": "Bearer junk"}).status_code == 401


def test_health_is_public(client):
    assert client.get("/api/health").json()["status"] == "ok"


def test_list_and_search_patients(client, nurse):
    r = client.get("/api/patients", headers=nurse)
    assert r.status_code == 200 and r.json()[0]["risk_label"] == "PENDING HANDOFF"
    assert client.get("/api/patients?q=zzz", headers=nurse).json() == []


def test_only_admin_or_doctor_can_create_patients(client, nurse, doctor):
    body = {"name": "New Person", "date_of_birth": "1990-01-01", "ward": "W1", "diagnosis": "Obs"}
    assert client.post("/api/patients", json=body, headers=nurse).status_code == 403
    assert client.post("/api/patients", json=body, headers=doctor).status_code == 201


def test_only_admin_can_create_users(client, nurse, admin):
    body = {"name": "N2", "email": "n2@t.org", "password": "secret1", "role": "nurse"}
    assert client.post("/api/auth/users", json=body, headers=nurse).status_code == 403
    assert client.post("/api/auth/users", json=body, headers=admin).status_code == 201
    assert client.post("/api/auth/users", json=body, headers=admin).status_code == 409
    assert login(client, "n2@t.org", "secret1")


def test_create_handoff_runs_full_pipeline(client, nurse):
    r = client.post("/api/patients/1/handoffs", data={"transcript": NOTE, "language": "en"}, headers=nurse)
    assert r.status_code == 201
    h = r.json()
    assert h["sbar"]["sbar"]["recommendation"] and h["completeness"] > 0
    assert h["risk"]["level"] == "high"

    patient = client.get("/api/patients/1", headers=nurse).json()
    assert patient["risk_label"] == "HIGH RISK"
    assert "penicillin" in patient["allergies"].lower()
    assert patient["latest_vitals"]["spo2"] == 90

    meds = client.get("/api/patients/1/medications", headers=nurse).json()
    assert [m["name"].lower() for m in meds] == ["ceftriaxone"]

    kinds = {t["event_type"] for t in client.get("/api/patients/1/timeline", headers=nurse).json()}
    assert {"handoff", "vitals", "medication", "risk", "allergy"} <= kinds


def test_doctor_cannot_create_handoff(client, doctor):
    assert client.post("/api/patients/1/handoffs", data={"transcript": NOTE}, headers=doctor).status_code == 403


def test_handoff_validation(client, nurse):
    assert client.post("/api/patients/1/handoffs", data={"transcript": "   "}, headers=nurse).status_code == 422
    assert client.post("/api/patients/99/handoffs", data={"transcript": NOTE}, headers=nurse).status_code == 404


def test_transcribe_preview_then_save_with_audio(client, nurse):
    r = client.post("/api/transcribe", files={"audio": ("handoff.webm", b"fake-audio-bytes", "audio/webm")},
                    data={"language": "en"}, headers=nurse)
    assert r.status_code == 200
    data = r.json()
    assert data["transcript"] and data["summary"]["sbar"] and data["recording_file"].endswith("handoff.webm")

    saved = client.post("/api/patients/1/handoffs",
                        data={"transcript": data["transcript"], "recording_file": data["recording_file"]}, headers=nurse)
    assert saved.status_code == 201 and saved.json()["has_audio"] is True
    audio = client.get(f"/api/handoffs/{saved.json()['id']}/audio", headers=nurse)
    assert audio.status_code == 200 and audio.content == b"fake-audio-bytes"


def test_empty_audio_rejected(client, nurse):
    r = client.post("/api/transcribe", files={"audio": ("a.webm", b"", "audio/webm")}, headers=nurse)
    assert r.status_code == 400


def test_recording_path_traversal_rejected(client, nurse):
    r = client.post("/api/patients/1/handoffs",
                    data={"transcript": NOTE, "recording_file": "../../etc/passwd"}, headers=nurse)
    assert r.status_code == 422


def test_transcription_failure_surfaces_readable_error(client, nurse):
    from app.services import stt
    def boom(path, lang): raise RuntimeError("model unavailable")
    stt.set_transcriber(boom)
    r = client.post("/api/transcribe", files={"audio": ("a.webm", b"x", "audio/webm")}, headers=nurse)
    assert r.status_code == 500 and "model unavailable" in r.json()["detail"]


def test_summarise_endpoint(client, nurse):
    r = client.post("/api/summarise", json={"transcript": NOTE}, headers=nurse)
    assert r.status_code == 200 and r.json()["entities"]["medications"]


def test_dashboard_counts(client, nurse):
    d = client.get("/api/dashboard", headers=nurse).json()
    assert d["patients"] == 1 and d["pending_handoffs"] == 1 and d["critical"] == 0
    client.post("/api/patients/1/handoffs", data={"transcript": NOTE}, headers=nurse)
    d = client.get("/api/dashboard", headers=nurse).json()
    assert d["critical"] == 1 and d["pending_handoffs"] == 0 and d["handoffs_today"] == 1
    assert d["recent"][0]["patient_name"] == "John Smith"


def test_ask_allergy_and_retrieval(client, nurse):
    client.post("/api/patients/1/handoffs", data={"transcript": NOTE}, headers=nurse)
    a = client.get("/api/patients/1/ask", params={"q": "What is the patient allergic to?"}, headers=nurse).json()
    assert "penicillin" in a["answer"].lower()
    r = client.get("/api/patients/1/ask", params={"q": "What antibiotic is planned at 10 pm?"}, headers=nurse).json()
    assert "ceftriaxone" in r["answer"].lower()
    n = client.get("/api/patients/1/ask", params={"q": "football score"}, headers=nurse).json()
    assert n["sources"] == []


def test_handoff_history_order(client, nurse):
    client.post("/api/patients/1/handoffs", data={"transcript": "First note. Heart rate 70."}, headers=nurse)
    client.post("/api/patients/1/handoffs", data={"transcript": "Second note. Heart rate 71."}, headers=nurse)
    ids = [h["id"] for h in client.get("/api/patients/1/handoffs", headers=nurse).json()]
    assert ids == sorted(ids, reverse=True)


def test_risk_change_is_logged_once(client, nurse):
    client.post("/api/patients/1/handoffs", data={"transcript": "Comfortable. Heart rate 70."}, headers=nurse)
    client.post("/api/patients/1/handoffs", data={"transcript": "Comfortable again. Heart rate 72."}, headers=nurse)
    events = [t for t in client.get("/api/patients/1/timeline", headers=nurse).json() if t["event_type"] == "risk"]
    assert len(events) == 1


def test_handoff_without_vitals_does_not_reset_risk_to_stable(client, nurse):
    pid = client.get("/api/patients", headers=nurse).json()[0]["id"]
    high = client.post(f"/api/patients/{pid}/handoffs", headers=nurse, data={"transcript": NOTE}).json()
    assert high["risk"]["level"] == "high"
    vague = client.post(f"/api/patients/{pid}/handoffs", headers=nurse,
                        data={"transcript": "Patient in bed four. He ate breakfast and slept well."}).json()
    assert vague["risk"] is None                                   # nothing was assessed
    patient = client.get(f"/api/patients/{pid}", headers=nurse).json()
    assert patient["risk"]["level"] == "high"                      # previous risk kept
    events = [t["description"] for t in client.get(f"/api/patients/{pid}/timeline", headers=nurse).json()]
    assert any("Risk not updated" in e for e in events)
