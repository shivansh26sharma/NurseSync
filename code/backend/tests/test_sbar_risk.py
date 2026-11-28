"""Unit tests for the SBAR summariser, entity extraction and risk score."""
from app.services import risk, sbar

NOTE = ("Patient in bed four, post-op day two. History of diabetes. Allergic to penicillin. "
        "Blood pressure 90 over 60, heart rate 112, oxygen saturation 93 percent, temperature 38.4. "
        "She is deteriorating and a bit drowsy. Continue ceftriaxone 1 g IV every 12 hours. "
        "Please monitor overnight and call the doctor if sats drop.")


def test_sbar_has_all_four_sections():
    out = sbar.summarise(NOTE)
    for key in ("situation", "background", "assessment", "recommendation"):
        assert out["sbar"][key], f"{key} empty"


def test_allergy_drug_is_not_a_medication():
    out = sbar.summarise(NOTE)
    names = [m["name"].lower() for m in out["entities"]["medications"]]
    assert "ceftriaxone" in names
    assert "penicillin" not in names
    assert any("penicillin" in a.lower() for a in out["entities"]["allergies"])


def test_vitals_extracted():
    v = sbar.summarise(NOTE)["entities"]["vitals"]
    assert v["blood_pressure"].startswith("90/60")
    assert v["heart_rate"].startswith("112")
    assert v["spo2"] == "93%"


def test_medication_dose_route_timing():
    meds = sbar.summarise(NOTE)["entities"]["medications"]
    cef = next(m for m in meds if m["name"].lower() == "ceftriaxone")
    assert cef["dose"] == "1 g" and cef["route"] == "IV"


def test_empty_transcript_is_safe():
    out = sbar.summarise("")
    assert out["completeness"]["score"] == 0 and out["narrative"] == ""


def test_completeness_drops_when_fields_missing():
    full = sbar.summarise(NOTE)["completeness"]["score"]
    partial = sbar.summarise("Patient is comfortable.")["completeness"]["score"]
    assert full > partial


def test_risk_high_for_deteriorating_patient():
    nums = risk.parse_vitals(sbar.summarise(NOTE)["entities"]["vitals"])
    r = risk.assess(nums, NOTE)
    assert r["level"] == "high" and r["score"] >= 7
    assert any("deteriorat" in e.lower() for e in r["explanation"])


def test_risk_low_for_normal_vitals():
    text = "Patient comfortable. Heart rate 72, blood pressure 120 over 80, oxygen saturation 98 percent, temperature 36.8."
    nums = risk.parse_vitals(sbar.summarise(text)["entities"]["vitals"])
    r = risk.assess(nums, text)
    assert r["level"] == "low" and r["score"] == 0


def test_single_extreme_parameter_is_at_least_medium():
    r = risk.assess({"spo2": 88.0}, "")
    assert r["level"] == "medium"


def test_fahrenheit_is_converted():
    nums = risk.parse_vitals({"temperature": "101°F"})
    assert 38 < nums["temperature_c"] < 39


def test_contingency_plans_do_not_add_concern_points():
    from app.services import risk, sbar
    calm = "Patient in bed four. He is stable. Heart rate 72, oxygen saturation 98 percent. Please call the doctor if he gets worse."
    out = sbar.summarise(calm)
    rk = risk.assess(risk.parse_vitals(out["entities"]["vitals"]), out["analysis_text"])
    assert rk["score"] == 0 and rk["level"] == "low"
    urgent = "Patient in bed four. He is deteriorating. Heart rate 72. Please escalate to the doctor now."
    out = sbar.summarise(urgent)
    assert risk.assess(risk.parse_vitals(out["entities"]["vitals"]), out["analysis_text"])["score"] == 4


def test_hindi_contingency_is_ignored():
    from app.services import risk, sbar
    t = "मरीज़ स्थिर है। हार्ट रेट 76। अगर सांस फूले तो डॉक्टर को बुलाएं।"
    out = sbar.summarise(t)
    assert risk.assess(risk.parse_vitals(out["entities"]["vitals"]), out["analysis_text"])["score"] == 0
