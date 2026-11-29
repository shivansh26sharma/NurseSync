"""Execute the documented NurseSync AI system test cases against the real application and
record the actual result of each. Usage: python benchmarks/run_test_cases.py <out.json>"""
import datetime as dt, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from tests import conftest as c          # sets in-memory DB env
from fastapi.testclient import TestClient
from app import models
from app.config import settings
from app.database import Base, get_db
from app.main import app
from app.security import hash_password
from app.services import llm, risk, sbar, stt

NOTE = ("Patient in bed four. Allergic to penicillin. Heart rate 118, oxygen saturation 90 percent, "
        "blood pressure 95 over 60, temperature 38.6. She is deteriorating. "
        "Give ceftriaxone 1 g IV at 10 pm. Please monitor closely and call the doctor if worse.")
NORMAL = "Patient comfortable. Heart rate 72, blood pressure 120 over 80, oxygen saturation 98 percent, temperature 36.8."
HI_PARA = ("बेड नंबर नौ पर मरीज़ रमेश चंद्र, उम्र 68 साल, हार्ट फेल्योर के लिए भर्ती। उन्हें हाई बीपी का इतिहास है और पेनिसिलिन से एलर्जी है। "
           "आज सुबह से हालत में थोड़ा सुधार है और मरीज़ होश में है। हार्ट रेट 96, ऑक्सीजन सैचुरेशन 94 प्रतिशत, ब्लड प्रेशर 138 बटा 86, तापमान 37.4, रेस्पिरेटरी रेट 20। "
           "फ्यूरोसेमाइड 40 मिलीग्राम आईवी सुबह 8 बजे दें और एम्लोडिपिन 5 मिलीग्राम मुंह से रात 8 बजे दें। कृपया दिन में दो बार वज़न चेक करें और अगर सांस फूले तो डॉक्टर को बुलाएं।")
HI_SICK = ("बेड नंबर चार पर मरीज़ राम कुमार, निमोनिया के लिए भर्ती। पेनिसिलिन से एलर्जी है। रात में हालत बिगड़ रही है। "
           "हार्ट रेट 118, ऑक्सीजन सैचुरेशन 90 प्रतिशत, ब्लड प्रेशर 95 बटा 60, तापमान 38.6, रेस्पिरेटरी रेट 26। "
           "सेफ्ट्रियाक्सोन 1 ग्राम आईवी रात 10 बजे दें।")
HINGLISH = ("Bed four par patient Ram Kumar. Penicillin se allergy hai. Condition deteriorating hai. "
            "Heart rate 118, oxygen saturation 90 percent, blood pressure 95 over 60, temperature 38.6. Ceftriaxone 1 gram IV raat 10 baje dena.")

def fresh():
    Base.metadata.drop_all(c.engine); Base.metadata.create_all(c.engine)
    s = c.TestingSession()
    icu = models.Ward(name="ICU"); s.add(icu)
    for n, e, p, r in [("Sarah", "sarah@t.org", "nurse123", "nurse"), ("Dr W", "doc@t.org", "doctor123", "doctor"), ("Admin", "admin@t.org", "admin123", "admin")]:
        u = models.User(name=n, email=e, password_hash=hash_password(p), role=r)
        if r == "nurse": u.wards = [icu]
        s.add(u)
    s.add(models.Patient(name="John Smith", date_of_birth=dt.date(1962, 3, 14), ward="ICU", bed="4", doctor="Dr W", diagnosis="Pneumonia"))
    s.commit()
    app.dependency_overrides[get_db] = lambda: s
    stt.set_transcriber(lambda p, l: ("Patient in bed four. Oxygen saturation 96 percent, heart rate 88.", l or "en", 0.99))
    settings.llm_enabled = False; llm.set_generator(None)
    return TestClient(app)

def H(cl, who):
    e, p = {"nurse": ("sarah@t.org", "nurse123"), "doctor": ("doc@t.org", "doctor123"), "admin": ("admin@t.org", "admin123")}[who]
    return {"Authorization": "Bearer " + cl.post("/api/auth/login", json={"email": e, "password": p}).json()["access_token"]}

def post(cl, h, text, **kw):
    return cl.post("/api/patients/1/handoffs", data={"transcript": text, **kw}, headers=h)

def ent(text): return sbar.summarise(text)
def rk(text):
    o = ent(text); return risk.assess(risk.parse_vitals(o["entities"]["vitals"]), o["analysis_text"])

# ---- each test returns (passed, actual-result text) -------------------------------------------
def a1():
    cl = fresh(); r = cl.post("/api/auth/login", json={"email": "sarah@t.org", "password": "wrong"})
    return r.status_code == 401 and "access_token" not in r.text, f"HTTP {r.status_code}; no token issued."
def a2():
    cl = fresh(); r = cl.post("/api/auth/login", json={"email": "sarah@t.org", "password": "nurse123"}); j = r.json()
    return r.status_code == 200 and j["user"]["role"] == "nurse" and j["access_token"], f"HTTP {r.status_code}; role '{j['user']['role']}'; token issued."
def a3():
    cl = fresh(); r = cl.post("/api/auth/login", json={"email": "nobody@t.org", "password": "x"})
    return r.status_code == 401, f"HTTP {r.status_code} for unknown email."
def a4():
    cl = fresh(); n = cl.get("/api/patients").status_code; j = cl.get("/api/patients", headers={"Authorization": "Bearer junk"}).status_code
    return n == 401 and j == 401, f"No token: HTTP {n}. Invalid token: HTTP {j}."
def a5():
    cl = fresh(); h = H(cl, "nurse"); r = cl.get("/api/auth/me", headers=h).json()
    return r["email"] == "sarah@t.org" and r["role"] == "nurse", f"/me returned {r['email']} ({r['role']})."
def a6():
    cl = fresh(); r = cl.get("/api/health"); return r.status_code == 200 and r.json()["status"] == "ok", f"HTTP {r.status_code}, body {r.json()}."

def r1():
    cl = fresh(); h = H(cl, "doctor"); r = post(cl, h, NOTE); n = len(cl.get("/api/patients/1/handoffs", headers=h).json())
    return r.status_code == 403 and n == 0, f"Save returned HTTP {r.status_code}; handoffs stored: {n}."
def r2():
    cl = fresh(); h = H(cl, "nurse"); r = cl.post("/api/patients", json={"name": "New", "date_of_birth": "1990-01-01", "ward": "W1", "diagnosis": "Obs"}, headers=h)
    n = len(cl.get("/api/patients", headers=h).json()); return r.status_code == 403 and n == 1, f"HTTP {r.status_code}; patients in list: {n}."
def r3():
    cl = fresh(); body = {"name": "N2", "email": "n2@t.org", "password": "secret1", "role": "nurse"}
    n = cl.post("/api/auth/users", json=body, headers=H(cl, "nurse")).status_code; a = cl.post("/api/auth/users", json=body, headers=H(cl, "admin")).status_code
    d = cl.post("/api/auth/users", json=body, headers=H(cl, "admin")).status_code
    return (n, a, d) == (403, 201, 409), f"Nurse: HTTP {n}. Admin: HTTP {a}. Admin duplicate email: HTTP {d}."
def r4():
    cl = fresh(); settings.llm_enabled = True; llm.set_generator(lambda t: "x")
    r = cl.post("/api/ai-summary", json={"transcript": NOTE}, headers=H(cl, "doctor")); settings.llm_enabled = False
    return r.status_code == 403, f"Doctor request for AI summary: HTTP {r.status_code}."

def p1():
    cl = fresh(); h = H(cl, "nurse"); r = cl.get("/api/patients", headers=h).json()
    return r[0]["risk_label"] == "PENDING HANDOFF", f"Risk label before any handoff: '{r[0]['risk_label']}'."
def p2():
    cl = fresh(); h = H(cl, "nurse"); r = cl.get("/api/patients?q=zzz", headers=h).json(); f = cl.get("/api/patients?q=John", headers=h).json()
    return r == [] and len(f) == 1, f"Search 'zzz': {len(r)} results. Search 'John': {len(f)} result."
def p3():
    cl = fresh(); h = H(cl, "doctor"); r = cl.post("/api/patients", json={"name": "New Person", "date_of_birth": "1990-01-01", "ward": "W1", "diagnosis": "Obs"}, headers=h)
    n = [p["name"] for p in cl.get("/api/patients", headers=h).json()]
    return r.status_code == 201 and "New Person" in n, f"HTTP {r.status_code}; patient names now: {n}."

def h1():
    cl = fresh(); h = H(cl, "nurse"); r = post(cl, h, NOTE, language="en"); j = r.json(); p = cl.get("/api/patients/1", headers=h).json()
    meds = [m["name"] for m in cl.get("/api/patients/1/medications", headers=h).json()]
    kinds = sorted({t["event_type"] for t in cl.get("/api/patients/1/timeline", headers=h).json()})
    ok = r.status_code == 201 and j["risk"]["level"] == "high" and p["risk_label"] == "HIGH RISK" and "penicillin" in p["allergies"].lower() and p["latest_vitals"]["spo2"] == 90 and [m.lower() for m in meds] == ["ceftriaxone"] and {"handoff", "vitals", "medication", "risk", "allergy"} <= set(kinds)
    return ok, f"HTTP {r.status_code}. Risk {j['risk']['level']} (score {j['risk']['score']}), completeness {j['completeness']}%. Label {p['risk_label']}; allergy '{p['allergies']}'; SpO2 {p['latest_vitals']['spo2']}; medications {meds}. Timeline: {', '.join(kinds)}."
def h2():
    cl = fresh(); h = H(cl, "nurse"); r = post(cl, h, "   "); return r.status_code == 422, f"HTTP {r.status_code} for a whitespace-only transcript."
def h3():
    cl = fresh(); h = H(cl, "nurse"); r = cl.post("/api/patients/99/handoffs", data={"transcript": NOTE}, headers=h); return r.status_code == 404, f"HTTP {r.status_code} for patient 99."
def h4():
    cl = fresh(); h = H(cl, "nurse"); post(cl, h, "First note. Heart rate 70."); post(cl, h, "Second note. Heart rate 71.")
    ids = [x["id"] for x in cl.get("/api/patients/1/handoffs", headers=h).json()]; return ids == sorted(ids, reverse=True) and len(ids) == 2, f"Handoff ids returned: {ids}."
def h5():
    cl = fresh(); h = H(cl, "nurse"); stt.set_transcriber(lambda p, l: ("Patient in bed four. Heart rate 88.", "en", 0.99))
    r = cl.post("/api/transcribe", files={"audio": ("handoff.webm", b"fake-audio-bytes", "audio/webm")}, data={"language": "en"}, headers=h); j = r.json()
    s = post(cl, h, j["transcript"], recording_file=j["recording_file"]); a = cl.get(f"/api/handoffs/{s.json()['id']}/audio", headers=h)
    ok = r.status_code == 200 and j["summary"]["sbar"] and s.status_code == 201 and s.json()["has_audio"] and a.content == b"fake-audio-bytes"
    return ok, f"Transcribe HTTP {r.status_code}; save HTTP {s.status_code}; has_audio {s.json()['has_audio']}; audio retrieved intact: {a.content == b'fake-audio-bytes'}."
def h6():
    cl = fresh(); h = H(cl, "nurse"); r = cl.post("/api/transcribe", files={"audio": ("a.webm", b"", "audio/webm")}, headers=h); return r.status_code == 400, f"HTTP {r.status_code} for an empty audio file."
def h7():
    cl = fresh(); h = H(cl, "nurse"); r = post(cl, h, NOTE, recording_file="../../etc/passwd"); n = len(cl.get("/api/patients/1/handoffs", headers=h).json())
    return r.status_code == 422 and n == 0, f"HTTP {r.status_code}; handoffs stored: {n}."
def h8():
    cl = fresh(); h = H(cl, "nurse")
    def boom(p, l): raise RuntimeError("model unavailable")
    stt.set_transcriber(boom); r = cl.post("/api/transcribe", files={"audio": ("a.webm", b"x", "audio/webm")}, headers=h)
    return r.status_code == 500 and "model unavailable" in r.json()["detail"], f"HTTP {r.status_code}; detail: '{r.json()['detail']}'."

def s1():
    o = ent("Patient in bed four, post-op day two. History of diabetes. Allergic to penicillin. Blood pressure 90 over 60, heart rate 112, oxygen saturation 93 percent, temperature 38.4. She is deteriorating. Continue ceftriaxone 1 g IV every 12 hours. Please monitor overnight.")
    e = [k for k in ("situation", "background", "assessment", "recommendation") if not o["sbar"][k]]; return not e, f"Empty sections: {e or 'none'}; completeness {o['completeness']['score']}%."
def s2():
    v = ent("Blood pressure 90 over 60, heart rate 112, oxygen saturation 93 percent, temperature 38.4, respiratory rate 22.")["entities"]["vitals"]
    return v["blood_pressure"].startswith("90/60") and v["heart_rate"].startswith("112") and v["spo2"] == "93%", f"Extracted vitals: {v}."
def s3():
    m = ent("Continue ceftriaxone 1 g IV every 12 hours.")["entities"]["medications"]; x = m[0] if m else {}
    return x.get("name", "").lower() == "ceftriaxone" and x.get("dose") == "1 g" and x.get("route") == "IV", f"Extracted medication: {m}."
def s4():
    o = ent("Patient in bed four. Allergic to penicillin. Heart rate 80. Give paracetamol 1 g orally at 6 am.")["entities"]
    m = [x["name"].lower() for x in o["medications"]]; a = [x.lower() for x in o["allergies"]]; return m == ["paracetamol"] and a == ["penicillin"], f"Medications {m}; allergies {a}."
def s5():
    n = risk.parse_vitals({"temperature": "101°F"}); return 38 < n["temperature_c"] < 39, f"101 F converted to {n['temperature_c']:.1f} C."
def s6():
    o = ent(""); return o["completeness"]["score"] == 0 and o["narrative"] == "", f"Completeness {o['completeness']['score']}%, narrative empty: {o['narrative'] == ''}."
def s7():
    f = ent(NOTE)["completeness"]["score"]; p = ent("Patient is comfortable.")["completeness"]["score"]; return f > p, f"Full note {f}%, one-line note {p}%."
def s8():
    m = {x["name"]: x for x in ent("Give ceftriaxone 1 g IV at 9 pm and insulin 8 units at 7 am.")["entities"]["medications"]}
    return m["Ceftriaxone"]["dose"] == "1 g" and m["Insulin"]["dose"] == "8 units" and m["Insulin"]["timing"] == "7 am", f"Ceftriaxone {m['Ceftriaxone']['dose']} at {m['Ceftriaxone']['timing']}; insulin {m['Insulin']['dose']} at {m['Insulin']['timing']}."

def k1():
    r = rk(NORMAL); return r["level"] == "low" and r["score"] == 0, f"Level {r['level']}, score {r['score']}."
def k2():
    r = rk(NOTE); return r["level"] == "high" and r["score"] >= 7 and any("deteriorat" in e.lower() for e in r["explanation"]), f"Level {r['level']}, score {r['score']}; reasons: {'; '.join(r['explanation'][:3])}."
def k3():
    r = risk.assess({"spo2": 88.0}, ""); return r["level"] == "medium", f"SpO2 88 alone: level {r['level']}, score {r['score']}."
def k4():
    cl = fresh(); h = H(cl, "nurse"); post(cl, h, NOTE); v = post(cl, h, "Patient in bed four. He ate breakfast and slept well.").json()
    p = cl.get("/api/patients/1", headers=h).json(); ev = [t["description"] for t in cl.get("/api/patients/1/timeline", headers=h).json()]; n = any("Risk not updated" in e for e in ev)
    return v["risk"] is None and p["risk"]["level"] == "high" and n, f"New risk object: {v['risk']}; patient risk: {p['risk']['level']}; 'Risk not updated' event: {n}."
def k5():
    a = rk("Patient in bed four. He is stable. Heart rate 72, oxygen saturation 98 percent. Please call the doctor if he gets worse.")
    b = rk("Patient in bed four. He is deteriorating. Heart rate 72. Please escalate to the doctor now.")
    return a["score"] == 0 and b["score"] == 4, f"Contingency sentence: score {a['score']}. Real concern: score {b['score']}."
def k6():
    cl = fresh(); h = H(cl, "nurse"); post(cl, h, "Comfortable. Heart rate 70."); post(cl, h, "Comfortable again. Heart rate 72.")
    n = len([t for t in cl.get("/api/patients/1/timeline", headers=h).json() if t["event_type"] == "risk"]); return n == 1, f"Risk events on timeline after two unchanged handoffs: {n}."
def k7():
    cl = fresh(); h = H(cl, "nurse"); lv = []
    for t in ["Comfortable. Heart rate 70.", "Heart rate 112, oxygen saturation 93 percent, temperature 38.4.", NOTE]:
        lv.append(post(cl, h, t).json()["risk"]["level"])
    return lv == ["low", "medium", "high"], f"Risk levels after three handoffs: {lv}."

def i1():
    cl = fresh(); h = H(cl, "nurse"); r = post(cl, h, HI_PARA, language="hi"); j = r.json(); p = cl.get("/api/patients/1", headers=h).json(); v = p["latest_vitals"]
    meds = {m["name"].lower(): f'{m["dose"]} {m["route"]} {m["timing"]}' for m in cl.get("/api/patients/1/medications", headers=h).json()}
    ok = r.status_code == 201 and j["completeness"] == 100 and j["risk"]["score"] == 2 and j["risk"]["level"] == "low" and (v["heart_rate"], v["spo2"], v["temperature_c"], v["respiratory_rate"], v["systolic"], v["diastolic"]) == (96, 94, 37.4, 20, 138, 86) and "penicillin" in p["allergies"].lower() and set(meds) == {"furosemide", "amlodipine"} and j["transcript"] == HI_PARA
    return ok, f"HTTP {r.status_code}. Completeness {j['completeness']}%; risk {j['risk']['level']} (score {j['risk']['score']}). HR {v['heart_rate']}, SpO2 {v['spo2']}, BP {v['systolic']}/{v['diastolic']}, Temp {v['temperature_c']}, RR {v['respiratory_rate']}. Medications {meds}. Allergy '{p['allergies']}'. Original text stored unchanged: {j['transcript'] == HI_PARA}."
def i2():
    cl = fresh(); h = H(cl, "nurse"); r = post(cl, h, HI_SICK, language="hi"); j = r.json()
    return r.status_code == 201 and j["risk"]["level"] == "high", f"HTTP {r.status_code}; risk {j['risk']['level']} (score {j['risk']['score']}); reasons: {'; '.join(j['risk']['explanation'][:3])}."
def i3():
    o = ent(HI_SICK); shown = " ".join(s for v in o["sbar"].values() for s in v); return "पेनिसिलिन" in shown and "penicillin" not in shown.lower(), "Displayed SBAR contains the original Devanagari word and no English substitute."
def i4():
    a = ent("मरीज़ स्थिर है। कोई एलर्जी नहीं है। हार्ट रेट 76।")["entities"]["allergies"]; return a == ["No known drug allergies"], f"Allergies: {a}."
def i5():
    a = ent("सल्फा दवाओं से एलर्जी है।")["entities"]["allergies"]; return a == ["Sulfa"], f"Allergies: {a}."
def i6():
    v = ent("हार्ट रेट एक सौ चार, ऑक्सीजन सैचुरेशन चौरानवे प्रतिशत, ब्लड प्रेशर एक सौ आठ बटा सत्तर, तापमान अड़तीस पॉइंट चार, रेस्पिरेटरी रेट बाईस।")["entities"]["vitals"]
    ok = v["heart_rate"] == "104 bpm" and v["spo2"] == "94%" and v["blood_pressure"] == "108/70 mmHg" and v["temperature"] == "38.4°C" and v["respiratory_rate"] == "22 /min"
    return ok, f"Vitals from spoken number words: {v}."
def i7():
    e = ent("बेट 5 पर मरीज मोहन लाल है। दिल की दधकन 104 है। एमोक्सिसिलिन से एलर्जी है। अक्सिजन स्तर 94 प्रतिषत, रक्त चाप 108 बटा 70, तापमान 38.4, रेस्पिरेटरी रेट 22, इंसुलिन दस युन।")["entities"]
    ok = e["vitals"]["heart_rate"] == "104 bpm" and e["vitals"]["spo2"] == "94%" and e["allergies"] == ["Amoxicillin"] and e["medications"][0]["dose"] == "10 units"
    return ok, f"HR {e['vitals']['heart_rate']}, SpO2 {e['vitals']['spo2']}, allergy {e['allergies']}, insulin dose {e['medications'][0]['dose']}."
def i8():
    a = ent(HINGLISH)["entities"]["allergies"]; return a == ["Penicillin"], f"Allergies from Hinglish: {a} (not the word 'hai')."
def i9():
    m = {x["name"]: x for x in ent("सेफ्ट्रियाक्सोन 1 ग्राम आईवी रात 9 बजे दें और इंसुलिन 8 यूनिट सुबह 7 बजे दें।")["entities"]["medications"]}
    ok = m["Ceftriaxone"]["dose"] == "1 g" and m["Ceftriaxone"]["timing"] == "9 pm" and m["Insulin"]["dose"] == "8 units" and m["Insulin"]["timing"] == "7 am" and "route" not in m["Insulin"]
    return ok, f"Ceftriaxone {m['Ceftriaxone']['dose']} {m['Ceftriaxone']['timing']}; insulin {m['Insulin']['dose']} {m['Insulin']['timing']}, no route."
def i10():
    a = rk("मरीज़ स्थिर है। हार्ट रेट 76। अगर सांस फूले तो डॉक्टर को बुलाएं।"); return a["score"] == 0, f"Risk score with a Hindi contingency sentence: {a['score']}."
def i11():
    o = ent("Patient in bed four. Allergic to penicillin. Heart rate 118."); return o["analysis_text"].startswith("Patient in bed four") and o["entities"]["allergies"] == ["Penicillin"], "English text passes through the normaliser unchanged."

def l1():
    cl = fresh(); h = H(cl, "nurse"); s = cl.get("/api/ai-summary/status", headers=h).json()["enabled"]; r = cl.post("/api/ai-summary", json={"transcript": NOTE}, headers=h)
    return s is False and r.status_code == 503, f"LLM enabled flag: {s}; summary request: HTTP {r.status_code}."
def l2():
    w = llm.check_grounding("Heart rate 118 and temperature 39.", NOTE); return len(w) == 1 and "39" in w[0], f"Warnings: {w}."
def l3():
    cl = fresh(); h = H(cl, "nurse"); settings.llm_enabled = True
    def boom(_): raise llm.LLMUnavailable("Could not reach the language model")
    llm.set_generator(boom); r = cl.post("/api/ai-summary", json={"transcript": NOTE}, headers=h); settings.llm_enabled = False; llm.set_generator(None)
    return r.status_code == 503 and "language model" in r.json()["detail"], f"HTTP {r.status_code}; detail: '{r.json()['detail']}'."
def l4():
    cl = fresh(); h = H(cl, "nurse"); settings.llm_enabled = True; llm.set_generator(lambda t: "Heart rate 118, saturation 90. Temperature 39 recorded.")
    r = cl.post("/api/ai-summary", json={"transcript": NOTE}, headers=h); settings.llm_enabled = False; llm.set_generator(None)
    return r.status_code == 200 and any("39" in w for w in r.json()["warnings"]), f"HTTP {r.status_code}; warnings: {r.json()['warnings']}."
def l5():
    cl = fresh(); h = H(cl, "nurse"); a = post(cl, h, NOTE, ai_summary="Short reviewed summary.", ai_model="llama3.2:3b").json(); b = post(cl, h, NOTE, ai_model="x").json()
    return a["ai_summary"] == "Short reviewed summary." and a["ai_model"] == "llama3.2:3b" and b["ai_summary"] == "" and b["ai_model"] == "", f"With summary: stored '{a['ai_summary']}' / '{a['ai_model']}'. Without: '{b['ai_summary']}' / '{b['ai_model']}'."

def q1():
    cl = fresh(); h = H(cl, "nurse"); post(cl, h, NOTE); a = cl.get("/api/patients/1/ask", params={"q": "What is the patient allergic to?"}, headers=h).json()
    return "penicillin" in a["answer"].lower(), f"Answer: '{a['answer'][:90]}'."
def q2():
    cl = fresh(); h = H(cl, "nurse"); post(cl, h, NOTE); a = cl.get("/api/patients/1/ask", params={"q": "What antibiotic is planned at 10 pm?"}, headers=h).json()
    n = cl.get("/api/patients/1/ask", params={"q": "football score"}, headers=h).json()
    return "ceftriaxone" in a["answer"].lower() and n["sources"] == [], f"Antibiotic answer mentions ceftriaxone: {'ceftriaxone' in a['answer'].lower()}; unrelated question returned {len(n['sources'])} sources."
def d1():
    cl = fresh(); h = H(cl, "nurse"); b = cl.get("/api/dashboard", headers=h).json(); post(cl, h, NOTE); a = cl.get("/api/dashboard", headers=h).json()
    ok = (b["patients"], b["pending_handoffs"], b["critical"]) == (1, 1, 0) and (a["critical"], a["pending_handoffs"], a["handoffs_today"]) == (1, 0, 1)
    return ok, f"Before: patients {b['patients']}, pending {b['pending_handoffs']}, critical {b['critical']}. After: critical {a['critical']}, pending {a['pending_handoffs']}, handoffs today {a['handoffs_today']}."

def case(id_, mod, scen, typ, pre, data, steps, exp, pri, fn, ev):
    return dict(id=id_, module=mod, scenario=scen, type=typ, pre=pre, data=data, steps=steps, expected=exp, priority=pri, fn=fn, evidence=ev)
NP = "Nurse (sarah@t.org) is signed in. Patient 1 (John Smith, ICU, bed 4) exists with no handoffs."
SV = "Service-level check; no sign-in needed."
CASES = [
 case("NS-AUTH-001","Authentication","Reject login with a wrong password","Negative","Server running with seeded users.","Email: sarah@t.org\nPassword: wrong","1. Send the login request.\n2. Check the response.","HTTP 401 and no access token.","High",a1,"test_api.py::test_login_success_and_failure"),
 case("NS-AUTH-002","Authentication","Accept login with valid credentials","Positive","Server running with seeded users.","Email: sarah@t.org\nPassword: nurse123","1. Send the login request.\n2. Read token and role.","HTTP 200, an access token and role nurse.","High",a2,"test_api.py::test_login_success_and_failure"),
 case("NS-AUTH-003","Authentication","Reject login for an unknown email","Negative","Server running.","Email: nobody@t.org","1. Send the login request.","HTTP 401.","Medium",a3,"manual API run"),
 case("NS-AUTH-004","Authentication","Protected routes reject missing or invalid tokens","Negative","Server running.","No token; token 'junk'","1. Request /api/patients without a token.\n2. Request it with a junk token.","Both requests return HTTP 401.","High",a4,"test_api.py::test_protected_routes_require_token"),
 case("NS-AUTH-005","Authentication","Signed-in user can read own profile","Positive","Nurse is signed in.","GET /api/auth/me","1. Sign in.\n2. Call /me.","Returns the nurse's email and role.","Medium",a5,"manual API run"),
 case("NS-AUTH-006","System","Health endpoint is public","Positive","Server running.","GET /api/health","1. Call the endpoint without a token.","HTTP 200 with status ok.","Low",a6,"test_api.py::test_health_is_public"),
 case("NS-RBAC-001","Access control","Doctor cannot save a nurse handoff","Negative","Doctor (doc@t.org) is signed in. Patient 1 exists.","Role: doctor\nTranscript: English handoff","1. Sign in as doctor.\n2. Submit a handoff.\n3. List handoffs.","HTTP 403; no handoff stored.","High",r1,"test_api.py::test_doctor_cannot_create_handoff"),
 case("NS-RBAC-002","Access control","Nurse cannot create a patient","Negative","Nurse is signed in.","Name: New, ward W1","1. Sign in as nurse.\n2. Create a patient.\n3. List patients.","HTTP 403; patient count unchanged.","High",r2,"test_api.py::test_only_admin_or_doctor_can_create_patients"),
 case("NS-RBAC-003","Access control","Only admin can create users; duplicate email rejected","Negative","Nurse and admin accounts exist.","New user n2@t.org (nurse)","1. Nurse tries to create a user.\n2. Admin creates it.\n3. Admin creates it again.","Nurse HTTP 403; admin HTTP 201; duplicate HTTP 409.","High",r3,"test_api.py::test_only_admin_can_create_users"),
 case("NS-RBAC-004","Access control","Doctor cannot request an AI summary","Negative","Language model enabled; doctor signed in.","Transcript: English handoff","1. Sign in as doctor.\n2. Request an AI summary.","HTTP 403.","Medium",r4,"test_llm.py::test_doctor_cannot_generate"),
 case("NS-PAT-001","Patients","New patient shows PENDING HANDOFF","Positive","Patient 1 has no handoff.","GET /api/patients","1. Sign in.\n2. List patients.","Risk label is PENDING HANDOFF.","Medium",p1,"test_api.py::test_list_and_search_patients"),
 case("NS-PAT-002","Patients","Search finds matches and returns empty for no match","Boundary","Patient John Smith exists.","q=zzz; q=John","1. Search 'zzz'.\n2. Search 'John'.","No results for 'zzz'; one result for 'John'.","Medium",p2,"test_api.py::test_list_and_search_patients"),
 case("NS-PAT-003","Patients","Doctor creates a patient","Positive","Doctor signed in.","Name: New Person, ward W1","1. Sign in as doctor.\n2. Create the patient.\n3. List patients.","HTTP 201; patient appears in the list.","Medium",p3,"test_api.py::test_only_admin_or_doctor_can_create_patients"),
 case("NS-HAND-001","Handoff pipeline","Save an English handoff and run the full pipeline","Positive",NP,"Transcript: heart rate 118, SpO2 90, BP 95/60, temp 38.6, penicillin allergy, ceftriaxone 1 g IV at 10 pm","1. Submit the handoff.\n2. Open the patient record, medications and timeline.","HTTP 201; risk HIGH; allergy, vitals and the single medication stored; timeline has handoff, vitals, medication, risk and allergy events.","High",h1,"test_api.py::test_create_handoff_runs_full_pipeline"),
 case("NS-HAND-002","Handoff pipeline","Reject an empty transcript","Negative",NP,"Transcript: three spaces","1. Submit the handoff.","HTTP 422.","High",h2,"test_api.py::test_handoff_validation"),
 case("NS-HAND-003","Handoff pipeline","Reject a handoff for an unknown patient","Negative","Nurse signed in.","Patient ID: 99","1. Submit a handoff for patient 99.","HTTP 404.","Medium",h3,"test_api.py::test_handoff_validation"),
 case("NS-HAND-004","Handoff pipeline","Handoff history is newest first","Positive",NP,"Two short handoffs","1. Save two handoffs.\n2. List history.","Both listed, newest first.","Low",h4,"test_api.py::test_handoff_history_order"),
 case("NS-HAND-005","Speech-to-text","Transcribe audio, review, then save with the recording","Positive",NP+" Speech engine stubbed.","Audio: 16 bytes, webm","1. Upload audio to /transcribe.\n2. Save the handoff with the returned recording.\n3. Fetch the audio.","Transcript and SBAR returned; saved handoff has audio; audio bytes returned unchanged.","High",h5,"test_api.py::test_transcribe_preview_then_save_with_audio"),
 case("NS-HAND-006","Speech-to-text","Reject an empty audio upload","Negative","Nurse signed in.","Audio: 0 bytes","1. Upload an empty file.","HTTP 400.","Medium",h6,"test_api.py::test_empty_audio_rejected"),
 case("NS-HAND-007","Security","Reject a recording path that escapes the upload folder","Negative",NP,"recording_file: ../../etc/passwd","1. Submit a handoff with that path.\n2. List handoffs.","HTTP 422; nothing stored.","High",h7,"test_api.py::test_recording_path_traversal_rejected"),
 case("NS-HAND-008","Speech-to-text","Speech engine failure gives a readable error","Negative","Nurse signed in; speech engine raises an error.","Audio: 1 byte","1. Upload audio.","HTTP 500 with the engine's message in the detail.","Medium",h8,"test_api.py::test_transcription_failure_surfaces_readable_error"),
 case("NS-SBAR-001","SBAR structuring","All four SBAR sections are filled","Positive",SV,"Post-op note with history, vitals, deterioration and a plan","1. Run the summariser.\n2. Check S, B, A and R.","No empty section.","High",s1,"test_sbar_risk.py::test_sbar_has_all_four_sections"),
 case("NS-SBAR-002","Entity extraction","Vital signs are extracted","Positive",SV,"BP 90 over 60, HR 112, SpO2 93 percent, temp 38.4, RR 22","1. Run the summariser.\n2. Read the vitals.","BP 90/60, HR 112, SpO2 93%.","High",s2,"test_sbar_risk.py::test_vitals_extracted"),
 case("NS-SBAR-003","Entity extraction","Medication name, dose and route are extracted","Positive",SV,"Continue ceftriaxone 1 g IV every 12 hours","1. Run the summariser.","Ceftriaxone, 1 g, IV.","High",s3,"test_sbar_risk.py::test_medication_dose_route_timing"),
 case("NS-SBAR-004","Entity extraction","An allergy drug is not listed as a medication","Positive",SV,"Allergic to penicillin; give paracetamol 1 g orally at 6 am","1. Run the summariser.","Medications: paracetamol only. Allergies: penicillin only.","High",s4,"test_sbar_risk.py::test_allergy_drug_is_not_a_medication"),
 case("NS-SBAR-005","Entity extraction","Fahrenheit temperature is converted","Boundary",SV,"101 F","1. Parse the vital.","About 38.3 C.","Medium",s5,"test_sbar_risk.py::test_fahrenheit_is_converted"),
 case("NS-SBAR-006","SBAR structuring","Empty transcript is handled safely","Boundary",SV,"Empty string","1. Run the summariser.","Completeness 0% and no narrative; no error.","Medium",s6,"test_sbar_risk.py::test_empty_transcript_is_safe"),
 case("NS-SBAR-007","SBAR structuring","Completeness drops when fields are missing","Positive",SV,"Full note vs 'Patient is comfortable.'","1. Score both notes.","Full note scores higher.","Medium",s7,"test_sbar_risk.py::test_completeness_drops_when_fields_missing"),
 case("NS-SBAR-008","Entity extraction","Two drugs in one sentence keep their own doses","Positive",SV,"Give ceftriaxone 1 g IV at 9 pm and insulin 8 units at 7 am.","1. Run the summariser.","Each drug has its own dose and time.","High",s8,"test_hindi.py::test_two_english_drugs_in_one_sentence"),
 case("NS-RISK-001","Risk scoring","Normal vitals give a LOW risk of 0","Positive",SV,"HR 72, BP 120/80, SpO2 98, temp 36.8","1. Score the note.","LOW, score 0.","High",k1,"test_sbar_risk.py::test_risk_low_for_normal_vitals"),
 case("NS-RISK-002","Risk scoring","A deteriorating patient scores HIGH with reasons","Positive",SV,"Deteriorating note with abnormal vitals","1. Score the note.","HIGH, score 7 or more, with a deterioration reason.","High",k2,"test_sbar_risk.py::test_risk_high_for_deteriorating_patient"),
 case("NS-RISK-003","Risk scoring","One extreme parameter raises risk to at least MEDIUM","Boundary",SV,"SpO2 88 only","1. Score the vital.","MEDIUM.","High",k3,"test_sbar_risk.py::test_single_extreme_parameter_is_at_least_medium"),
 case("NS-RISK-004","Risk scoring","A handoff without vitals does not reset a HIGH risk","Boundary","Patient has a saved HIGH-risk handoff.","'He ate breakfast and slept well.'","1. Save the second handoff.\n2. Open the patient and timeline.","No new risk; patient stays HIGH; timeline notes risk was not updated.","High",k4,"test_api.py::test_handoff_without_vitals_does_not_reset_risk_to_stable"),
 case("NS-RISK-005","Risk scoring","'Call the doctor if...' is not scored as a concern","Positive",SV,"Stable note with a contingency sentence; real concern note","1. Score both notes.","Contingency note scores 0; real concern scores 4.","High",k5,"test_sbar_risk.py::test_contingency_plans_do_not_add_concern_points"),
 case("NS-RISK-006","Risk scoring","An unchanged risk level is logged only once","Positive",NP,"Two normal handoffs","1. Save both handoffs.\n2. Count risk timeline events.","One risk event.","Medium",k6,"test_api.py::test_risk_change_is_logged_once"),
 case("NS-RISK-007","Risk scoring","Risk follows the patient's trend across handoffs","Positive",NP,"Normal; then HR 112, SpO2 93, temp 38.4; then the deteriorating note","1. Save three handoffs.\n2. Read each risk level.","LOW, then MEDIUM, then HIGH.","High",k7,"manual API run (screenshots in journal)"),
 case("NS-HIND-001","Hindi support","Hindi handoff is structured correctly and the original text is kept","Positive",NP,"Hindi paragraph with five vitals, two drugs, penicillin allergy and a contingency sentence","1. Submit the Hindi transcript.\n2. Open the patient record and medications.","Completeness 100%; all vitals; two drugs with own doses; allergy penicillin; risk 2 LOW; stored text unchanged.","High",i1,"test_hindi.py (extraction, contingency, original-kept)"),
 case("NS-HIND-002","Hindi support","Hindi deteriorating patient is HIGH risk","Positive",NP,"Hindi note: HR 118, SpO2 90, BP 95/60, temp 38.6, RR 26","1. Submit with language hi.","HTTP 201; risk HIGH with reasons.","High",i2,"test_hindi.py::test_api_saves_hindi_handoff_as_high_risk"),
 case("NS-HIND-003","Hindi support","Displayed summary keeps the Devanagari words","Positive",SV,"Hindi note with penicillin allergy","1. Run the summariser.\n2. Read the displayed SBAR.","Devanagari word shown; no English substitute.","Medium",i3,"test_hindi.py::test_original_words_are_kept_for_display"),
 case("NS-HIND-004","Hindi support","'No known allergy' is recognised in Hindi","Positive",SV,"'कोई एलर्जी नहीं है'","1. Run the summariser.","Allergies: No known drug allergies.","Medium",i4,"test_hindi.py::test_no_known_allergy_in_hindi"),
 case("NS-HIND-005","Hindi support","A drug-class allergy is recognised in Hindi","Positive",SV,"'सल्फा दवाओं से एलर्जी है'","1. Run the summariser.","Allergies: Sulfa.","Medium",i5,"test_hindi.py::test_drug_class_allergy_in_hindi"),
 case("NS-HIND-006","Hindi support","Spoken Hindi number words become digits after vital names","Positive",SV,"'एक सौ चार', 'चौरानवे प्रतिशत', ...","1. Run the summariser.","HR 104, SpO2 94, BP 108/70, temp 38.4, RR 22.","High",i6,"test_hindi.py::test_spoken_hindi_number_words_after_vital_names"),
 case("NS-HIND-007","Hindi support","Whisper spelling errors are recovered","Positive",SV,"A real Whisper transcript with misspelt vitals and drug","1. Run the summariser.","HR 104, SpO2 94, allergy Amoxicillin, insulin 10 units.","High",i7,"test_hindi.py::test_real_whisper_transcript_with_spelling_noise"),
 case("NS-HIND-008","Hindi support","Hinglish allergy is not read as the word 'hai'","Positive",SV,"'Penicillin se allergy hai.'","1. Run the summariser.","Allergies: Penicillin.","Medium",i8,"test_hindi.py::test_hinglish_allergy_is_not_the_word_hai"),
 case("NS-HIND-009","Hindi support","Two Hindi drugs in one sentence keep their own doses","Positive",SV,"Ceftriaxone 1 g IV 9 pm and insulin 8 units 7 am (Hindi)","1. Run the summariser.","Each drug has its own dose and time; insulin has no IV route.","High",i9,"test_hindi.py::test_two_drugs_in_one_sentence_keep_their_own_doses"),
 case("NS-HIND-010","Hindi support","A Hindi contingency sentence adds no risk","Positive",SV,"'अगर सांस फूले तो डॉक्टर को बुलाएं'","1. Score the note.","Score 0.","Medium",i10,"test_hindi.py::test_hindi_contingency_is_ignored"),
 case("NS-HIND-011","Hindi support","English text is unaffected by the Hindi normaliser","Positive",SV,"English note with penicillin allergy","1. Run the summariser.","Text and allergy unchanged.","Medium",i11,"test_hindi.py::test_english_is_unchanged"),
 case("NS-LLM-001","AI summary","AI summary is off by default","Negative","Server running with default settings.","POST /api/ai-summary","1. Check status.\n2. Request a summary.","Enabled is false; HTTP 503.","Medium",l1,"test_llm.py::test_disabled_by_default"),
 case("NS-LLM-002","AI summary","Invented numbers in an AI summary are flagged","Positive",SV,"Summary says temperature 39; transcript has 38.6","1. Run the grounding check.","One warning naming 39.","High",l2,"test_llm.py::test_grounding_flags_invented_numbers"),
 case("NS-LLM-003","AI summary","Unreachable language model gives a readable error","Negative","LLM enabled but the model server is down.","POST /api/ai-summary","1. Request a summary.","HTTP 503 with a readable message.","Medium",l3,"test_llm.py::test_unreachable_model_gives_readable_503"),
 case("NS-LLM-004","AI summary","AI summary endpoint returns grounding warnings","Positive","LLM enabled with a stub model.","Stub output contains an invented 39","1. Request a summary.","HTTP 200 with a warning for the invented number.","High",l4,"test_llm.py::test_summary_endpoint_with_stub"),
 case("NS-LLM-005","AI summary","Nurse-reviewed summary is stored; otherwise nothing is stored","Positive",NP,"With and without ai_summary","1. Save a handoff with a reviewed summary.\n2. Save one without.","First stores summary and model; second stores neither.","Medium",l5,"test_llm.py::test_reviewed_summary_is_saved_with_handoff"),
 case("NS-QA-001","Question answering","Allergy question is answered from the record","Positive",NP+" A handoff is saved.","'What is the patient allergic to?'","1. Ask the question.","Answer mentions penicillin.","Medium",q1,"test_api.py::test_ask_allergy_and_retrieval"),
 case("NS-QA-002","Question answering","Retrieval works and unrelated questions return no sources","Boundary",NP+" A handoff is saved.","'What antibiotic is planned at 10 pm?'; 'football score'","1. Ask both questions.","Ceftriaxone found; unrelated question has no sources.","Medium",q2,"test_api.py::test_ask_allergy_and_retrieval"),
 case("NS-DASH-001","Dashboard","Dashboard counts change after a high-risk handoff","Positive",NP,"One high-risk handoff","1. Read the dashboard.\n2. Save a handoff.\n3. Read it again.","Before: 1 patient, 1 pending, 0 critical. After: 1 critical, 0 pending, 1 handoff today.","Medium",d1,"test_api.py::test_dashboard_counts"),
]
if __name__ == "__main__":
    out = []
    for k in CASES:
        ok, actual = k["fn"]()
        row = {x: k[x] for x in ("id","module","scenario","type","pre","data","steps","expected","priority","evidence")}
        row.update(actual=actual, status="Pass" if ok else "Fail"); out.append(row)
        print(row["id"], row["status"], "-", actual[:110])
    Path(sys.argv[1]).write_text(json.dumps(out, ensure_ascii=False, indent=1))
    print(sum(r["status"] == "Pass" for r in out), "of", len(out), "passed")
