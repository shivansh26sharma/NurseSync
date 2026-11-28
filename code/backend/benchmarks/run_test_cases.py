"""Execute the six documented system test cases against the real application and
record the actual results. Usage: python benchmarks/run_test_cases.py <out.json>"""
import datetime as dt, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from tests import conftest as c          # sets in-memory DB env
from fastapi.testclient import TestClient
from app import models
from app.database import Base, get_db
from app.main import app
from app.security import hash_password
from app.services import stt

NOTE = ("Patient in bed four. Allergic to penicillin. Heart rate 118, oxygen saturation 90 percent, "
        "blood pressure 95 over 60, temperature 38.6. She is deteriorating. "
        "Give ceftriaxone 1 g IV at 10 pm. Please monitor closely and call the doctor if worse.")
HINDI = ("बेड नंबर नौ पर मरीज़ रमेश चंद्र, उम्र 68 साल, हार्ट फेल्योर के लिए भर्ती। उन्हें हाई बीपी का इतिहास है और पेनिसिलिन से एलर्जी है। "
         "आज सुबह से हालत में थोड़ा सुधार है और मरीज़ होश में है। हार्ट रेट 96, ऑक्सीजन सैचुरेशन 94 प्रतिशत, ब्लड प्रेशर 138 बटा 86, तापमान 37.4, रेस्पिरेटरी रेट 20। "
        "फ्यूरोसेमाइड 40 मिलीग्राम आईवी सुबह 8 बजे दें और एम्लोडिपिन 5 मिलीग्राम मुंह से रात 8 बजे दें। कृपया दिन में दो बार वज़न चेक करें और अगर सांस फूले तो डॉक्टर को बुलाएं।")

def fresh():
    Base.metadata.drop_all(c.engine); Base.metadata.create_all(c.engine)
    s = c.TestingSession()
    for n, e, p, r in [("Sarah", "sarah@t.org", "nurse123", "nurse"), ("Dr W", "doc@t.org", "doctor123", "doctor")]:
        s.add(models.User(name=n, email=e, password_hash=hash_password(p), role=r))
    s.add(models.Patient(name="John Smith", date_of_birth=dt.date(1962, 3, 14), ward="ICU", bed="4", doctor="Dr W", diagnosis="Pneumonia"))
    s.commit()
    app.dependency_overrides[get_db] = lambda: s
    stt.set_transcriber(lambda p, l: ("x", l or "en", 1.0))
    return TestClient(app)

def login(cl, e, p):
    return {"Authorization": "Bearer " + cl.post("/api/auth/login", json={"email": e, "password": p}).json()["access_token"]}

def t1():
    cl = fresh(); r = cl.post("/api/auth/login", json={"email": "sarah@t.org", "password": "wrong"})
    ok = r.status_code == 401 and "access_token" not in r.text
    after = cl.get("/api/patients").status_code
    return ok and after == 401, f"Login returned HTTP {r.status_code}; no token issued. Patient list without a token returned HTTP {after}."

def t2():
    cl = fresh(); h = login(cl, "doc@t.org", "doctor123")
    r = cl.post("/api/patients/1/handoffs", data={"transcript": NOTE}, headers=h)
    n = len(cl.get("/api/patients/1/handoffs", headers=h).json())
    return r.status_code == 403 and n == 0, f"Save returned HTTP {r.status_code}. Handoffs stored for patient 1: {n}."

def t3():
    cl = fresh(); h = login(cl, "sarah@t.org", "nurse123")
    r = cl.post("/api/patients/1/handoffs", data={"transcript": NOTE, "language": "en"}, headers=h)
    hj = r.json(); p = cl.get("/api/patients/1", headers=h).json()
    meds = [m["name"] for m in cl.get("/api/patients/1/medications", headers=h).json()]
    kinds = sorted({t["event_type"] for t in cl.get("/api/patients/1/timeline", headers=h).json()})
    ok = (r.status_code == 201 and hj["risk"]["level"] == "high" and "penicillin" in p["allergies"].lower()
          and p["latest_vitals"]["spo2"] == 90 and [m.lower() for m in meds] == ["ceftriaxone"] and p["risk_label"] == "HIGH RISK")
    return ok, (f"HTTP {r.status_code}. Risk {hj['risk']['level']} (score {hj['risk']['score']}), completeness {hj['completeness']}%. "
                f"Patient label {p['risk_label']}; allergies '{p['allergies']}'; SpO2 {p['latest_vitals']['spo2']}; medications {meds}. Timeline event types: {', '.join(kinds)}.")

def t4():
    cl = fresh(); h = login(cl, "sarah@t.org", "nurse123")
    cl.post("/api/patients/1/handoffs", data={"transcript": NOTE}, headers=h)
    v = cl.post("/api/patients/1/handoffs", data={"transcript": "Patient in bed four. He ate breakfast and slept well."}, headers=h).json()
    p = cl.get("/api/patients/1", headers=h).json()
    ev = [t["description"] for t in cl.get("/api/patients/1/timeline", headers=h).json()]
    note = any("Risk not updated" in e for e in ev)
    return v["risk"] is None and p["risk"]["level"] == "high" and note, (
        f"Second handoff risk object: {v['risk']}. Patient risk after it: {p['risk']['level']}. Timeline contains 'Risk not updated' entry: {note}.")

def t5():
    cl = fresh(); h = login(cl, "sarah@t.org", "nurse123")
    r = cl.post("/api/patients/1/handoffs", data={"transcript": HINDI, "language": "hi"}, headers=h); j = r.json()
    p = cl.get("/api/patients/1", headers=h).json(); v = p["latest_vitals"]
    meds = {m["name"].lower(): f'{m["dose"]} {m["route"]} {m["timing"]}' for m in cl.get("/api/patients/1/medications", headers=h).json()}
    ok = (r.status_code == 201 and j["completeness"] == 100 and j["risk"]["score"] == 2 and j["risk"]["level"] == "low"
          and (v["heart_rate"], v["spo2"], v["temperature_c"], v["respiratory_rate"], v["systolic"], v["diastolic"]) == (96, 94, 37.4, 20, 138, 86) and "penicillin" in p["allergies"].lower()
          and set(meds) == {"furosemide", "amlodipine"} and j["transcript"] == HINDI)
    return ok, (f"HTTP {r.status_code}. Completeness {j['completeness']}%; risk {j['risk']['level']} (score {j['risk']['score']}). "
                f"Vitals HR {v['heart_rate']}, SpO2 {v['spo2']}, BP {v['systolic']}/{v['diastolic']}, Temp {v['temperature_c']}, RR {v['respiratory_rate']}. "
                f"Medications {meds}. Allergy '{p['allergies']}'. Original Devanagari transcript stored unchanged: {j['transcript']==HINDI}.")

def t6():
    from app.services import sbar
    o = sbar.summarise("Patient in bed four. Allergic to penicillin. Heart rate 80. Give paracetamol 1 g orally at 6 am.")["entities"]
    meds = [m["name"].lower() for m in o["medications"]]; al = [a.lower() for a in o["allergies"]]
    return meds == ["paracetamol"] and al == ["penicillin"], f"Medications extracted: {meds}. Allergies extracted: {al}."

CASES = [
 ("NS-AUTH-001","Authentication","Reject login with a wrong password","Negative",
  "Server running with seeded users. Nurse account sarah@t.org exists (password nurse123).",
  "Email: sarah@t.org\nPassword: wrong",
  "1. Send a login request with the wrong password.\n2. Check the response status and body.\n3. Request the patient list without any token.",
  "Login is rejected with HTTP 401 and no access token is issued. The patient list without a token is also rejected with HTTP 401.","High",t1,"tests/test_api.py::test_login_success_and_failure, test_protected_routes_require_token"),
 ("NS-RBAC-001","Access control","Doctor role cannot save a nurse handoff","Negative",
  "Doctor dr (doc@t.org) is signed in. Patient 1 exists with no handoffs.",
  "Role: doctor\nPatient ID: 1\nTranscript: English handoff note (heart rate 118, SpO2 90, ...)",
  "1. Sign in as the doctor.\n2. Submit a handoff for patient 1.\n3. List handoffs for patient 1.",
  "Save is rejected with HTTP 403. No handoff is stored for patient 1.","High",t2,"tests/test_api.py::test_doctor_cannot_create_handoff"),
 ("NS-HANDOFF-001","Handoff pipeline","Save an English handoff and run the full pipeline","Positive",
  "Nurse is signed in. Patient 1 (John Smith, ICU, bed 4) has no handoffs.",
  "Transcript: 'Patient in bed four. Allergic to penicillin. Heart rate 118, oxygen saturation 90 percent, blood pressure 95 over 60, temperature 38.6. She is deteriorating. Give ceftriaxone 1 g IV at 10 pm.'",
  "1. Submit the transcript as a handoff for patient 1.\n2. Open the patient record.\n3. Open medications and the timeline.",
  "HTTP 201. Risk is HIGH. Patient shows HIGH RISK, allergy penicillin, SpO2 90. Medication list contains only ceftriaxone. Timeline has handoff, vitals, medication, risk and allergy events.","High",t3,"tests/test_api.py::test_create_handoff_runs_full_pipeline"),
 ("NS-RISK-001","Risk scoring","Handoff without vitals must not reset a HIGH risk","Boundary",
  "Nurse is signed in. Patient 1 already has a saved HIGH-risk handoff.",
  "Second transcript: 'Patient in bed four. He ate breakfast and slept well.' (no numbers, no concern words)",
  "1. Save the second handoff.\n2. Read the handoff response risk field.\n3. Open the patient record and timeline.",
  "No new risk is computed (risk is null). The patient's risk stays HIGH. The timeline records that risk was not updated because no vital signs were detected.","High",t4,"tests/test_api.py::test_handoff_without_vitals_does_not_reset_risk_to_stable"),
 ("NS-HINDI-001","Hindi support","Hindi handoff is structured correctly and original text is kept","Positive",
  "Nurse is signed in. Patient 1 has no handoffs.",
  "Language: hi\nTranscript: 68-year-old patient paragraph in Devanagari with HR 96, SpO2 94%, BP 138/86, temp 37.4, RR 20, furosemide 40 mg IV 8 am, amlodipine 5 mg oral 8 pm, penicillin allergy, and a contingency sentence 'call the doctor if breathless'.",
  "1. Submit the Hindi transcript.\n2. Read completeness and risk from the response.\n3. Open the patient record and medications.",
  "Completeness 100%. All five vitals extracted. Two medications with their own doses and routes. Allergy penicillin. Risk score 2 (LOW) because the contingency sentence adds no points. Stored transcript is identical to the Devanagari input.","High",t5,"tests/test_hindi.py (extraction, contingency, original-kept tests)"),
 ("NS-SBAR-001","Entity extraction","An allergy drug is not listed as a medication","Positive",
  "No login needed (service-level check).",
  "Text: 'Patient in bed four. Allergic to penicillin. Heart rate 80. Give paracetamol 1 g orally at 6 am.'",
  "1. Run the SBAR summariser on the text.\n2. Read the extracted medications and allergies.",
  "Medications: only paracetamol. Allergies: only penicillin.","Medium",t6,"tests/test_sbar_risk.py::test_allergy_drug_is_not_a_medication"),
]

if __name__ == "__main__":
    out = []
    for cid, mod, scen, typ, pre, data, steps, exp, pri, fn, ev in CASES:
        ok, actual = fn()
        out.append(dict(id=cid, module=mod, scenario=scen, type=typ, pre=pre, data=data, steps=steps, expected=exp,
                        actual=actual, status="Pass" if ok else "Fail", priority=pri, evidence=ev))
        print(cid, "Pass" if ok else "FAIL", "-", actual)
    Path(sys.argv[1]).write_text(json.dumps(out, ensure_ascii=False, indent=1))
