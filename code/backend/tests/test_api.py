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


def _second_patient(db):
    import datetime as dt
    from app import models
    p = models.Patient(name="Other Patient", date_of_birth=dt.date(1970, 1, 1), ward="ICU", bed="1",
                       doctor="Dr. Someone Else", diagnosis="Obs")
    db.add(p)
    db.commit()
    return p.id


def test_doctor_sees_only_assigned_patients(client, nurse, doctor, admin, db):
    other = _second_patient(db)
    assert [p["name"] for p in client.get("/api/patients", headers=doctor).json()] == ["John Smith"]
    assert len(client.get("/api/patients", headers=nurse).json()) == 2        # nurses see everyone
    assert len(client.get("/api/patients", headers=admin).json()) == 2        # admins see everyone
    assert client.get("/api/patients?q=Other", headers=doctor).json() == []
    for path in ("", "/timeline", "/handoffs", "/vitals", "/medications", "/ask?q=allergies"):
        assert client.get(f"/api/patients/{other}{path}", headers=doctor).status_code == 404, path
    assert client.get("/api/patients/1", headers=doctor).status_code == 200
    assert client.get(f"/api/patients/{other}", headers=nurse).status_code == 200


def test_doctor_cannot_open_handoffs_of_other_doctors_patients(client, nurse, doctor, db):
    other = _second_patient(db)
    mine = client.post("/api/patients/1/handoffs", data={"transcript": NOTE}, headers=nurse).json()["id"]
    theirs = client.post(f"/api/patients/{other}/handoffs", data={"transcript": NOTE}, headers=nurse).json()["id"]
    assert client.get(f"/api/handoffs/{mine}", headers=doctor).status_code == 200
    assert client.get(f"/api/handoffs/{theirs}", headers=doctor).status_code == 404
    assert client.get(f"/api/handoffs/{theirs}/audio", headers=doctor).status_code == 404


def test_doctor_dashboard_is_limited_to_own_patients(client, nurse, doctor, db):
    other = _second_patient(db)
    client.post(f"/api/patients/{other}/handoffs", data={"transcript": NOTE}, headers=nurse)
    d = client.get("/api/dashboard", headers=doctor).json()
    assert d["patients"] == 1 and d["critical"] == 0 and d["handoffs_today"] == 0 and d["recent"] == []
    n = client.get("/api/dashboard", headers=nurse).json()
    assert n["patients"] == 2 and n["critical"] == 1 and n["handoffs_today"] == 1


def test_doctor_created_patient_is_assigned_to_that_doctor(client, doctor):
    body = {"name": "New Person", "date_of_birth": "1990-01-01", "ward": "W1", "diagnosis": "Obs", "doctor": "Dr. Someone Else"}
    r = client.post("/api/patients", json=body, headers=doctor)
    assert r.status_code == 201 and r.json()["doctor"] == "Dr W"
    assert "New Person" in [p["name"] for p in client.get("/api/patients", headers=doctor).json()]


def _other_ward_patient(db):
    import datetime as dt
    from app import models
    db.add(models.Ward(name="Ward 9"))
    p = models.Patient(name="Far Away", date_of_birth=dt.date(1970, 1, 1), ward="Ward 9", bed="2", doctor="Dr W", diagnosis="Obs")
    db.add(p)
    db.commit()
    return p.id


def test_nurse_sees_and_records_only_for_assigned_wards(client, nurse, doctor, admin, db):
    far = _other_ward_patient(db)
    assert [p["name"] for p in client.get("/api/patients", headers=nurse).json()] == ["John Smith"]
    assert len(client.get("/api/patients", headers=admin).json()) == 2
    assert len(client.get("/api/patients", headers=doctor).json()) == 2         # doctor "Dr W" owns both
    assert client.get(f"/api/patients/{far}", headers=nurse).status_code == 404
    assert client.post(f"/api/patients/{far}/handoffs", data={"transcript": NOTE}, headers=nurse).status_code == 404
    assert client.post("/api/patients/1/handoffs", data={"transcript": NOTE}, headers=nurse).status_code == 201


def test_admin_sees_doctor_and_nurses_for_each_patient(client, nurse, doctor, admin, db):
    _other_ward_patient(db)
    r = client.get("/api/admin/assignments", headers=admin).json()
    john = next(p for p in r["patients"] if p["name"] == "John Smith")
    assert john["doctor"] == "Dr W" and john["ward"] == "ICU" and john["nurses"] == ["Sarah"]
    far = next(p for p in r["patients"] if p["name"] == "Far Away")
    assert far["nurses"] == []
    assert {w["name"] for w in r["wards"]} == {"ICU", "Ward 9"}
    assert r["nurses"][0]["wards"] == ["ICU"] and r["doctors"][0]["patients"] == ["John Smith", "Far Away"]
    assert client.get("/api/admin/assignments", headers=nurse).status_code == 403
    assert client.get("/api/admin/assignments", headers=doctor).status_code == 403


def test_admin_can_reassign_nurse_wards_and_patient_doctor(client, nurse, admin, db):
    far = _other_ward_patient(db)
    from app import models
    nid = db.query(models.User).filter_by(role="nurse").one().id
    r = client.put(f"/api/admin/nurses/{nid}/wards", json={"wards": ["ICU", "Ward 9"]}, headers=admin)
    assert r.status_code == 200 and r.json()["wards"] == ["ICU", "Ward 9"]
    assert client.get(f"/api/patients/{far}", headers=nurse).status_code == 200
    assert client.put(f"/api/admin/nurses/{nid}/wards", json={"wards": ["Nowhere"]}, headers=admin).status_code == 422
    assert client.put("/api/admin/nurses/999/wards", json={"wards": []}, headers=admin).status_code == 404
    assert client.patch(f"/api/admin/patients/{far}", json={"doctor": "Dr W"}, headers=admin).json()["doctor"] == "Dr W"
    assert client.patch(f"/api/admin/patients/{far}", json={"doctor": "Dr Nobody"}, headers=admin).status_code == 422
    assert client.patch(f"/api/admin/patients/{far}", json={"ward": "ICU"}, headers=admin).json()["ward"] == "ICU"
    assert client.patch(f"/api/admin/patients/{far}", json={"doctor": "Dr W"}, headers=nurse).status_code == 403


def test_hindi_questions_reach_the_structured_answers(client, nurse):
    client.post("/api/patients/1/handoffs", data={"transcript": NOTE}, headers=nurse)
    a = client.get("/api/patients/1/ask", params={"q": "मरीज़ को किस चीज़ से एलर्जी है?"}, headers=nurse).json()
    assert a["method"] == "structured" and "penicillin" in a["answer"].lower()
    m = client.get("/api/patients/1/ask", params={"q": "कौन सी दवा दी गई?"}, headers=nurse).json()
    assert m["method"] == "structured" and "ceftriaxone" in m["answer"].lower()


def test_audit_log_records_logins_views_handoffs_and_admin_changes(client, nurse, admin, db):
    client.post("/api/auth/login", json={"email": "sarah@t.org", "password": "wrong"})
    client.get("/api/patients/1", headers=nurse)
    client.post("/api/patients/1/handoffs", data={"transcript": NOTE}, headers=nurse)
    client.patch("/api/admin/patients/1", json={"doctor": "Dr W"}, headers=admin)
    rows = client.get("/api/admin/audit", headers=admin).json()
    actions = [r["action"] for r in rows]
    for a in ("login", "login.failed", "patient.view", "handoff.create", "patient.assign"):
        assert a in actions, a
    assert rows[0]["time"] >= rows[-1]["time"]                       # newest first
    only = client.get("/api/admin/audit?action=login.failed", headers=admin).json()
    assert only and all(r["action"] == "login.failed" for r in only)


def test_audit_log_is_admin_only(client, nurse, doctor):
    assert client.get("/api/admin/audit", headers=nurse).status_code == 403
    assert client.get("/api/admin/audit", headers=doctor).status_code == 403
    assert client.get("/api/admin/audit").status_code == 401


def test_audio_type_is_detected_from_file_header(tmp_path):
    from app.services.pipeline import sniff_audio_type
    mp4 = tmp_path / "a.webm"; mp4.write_bytes(b"\x00\x00\x00\x18ftypM4A " + b"\x00" * 8)
    webm = tmp_path / "b.webm"; webm.write_bytes(b"\x1aE\xdf\xa3" + b"\x00" * 8)
    assert sniff_audio_type(mp4) == "audio/mp4" and sniff_audio_type(webm) == "audio/webm"
