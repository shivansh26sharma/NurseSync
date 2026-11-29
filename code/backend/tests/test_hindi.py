"""Hindi and Hinglish support: normalisation, extraction, risk, and original-text preservation."""
from app.services import hindi, llm, risk, sbar

HINDI = ("बेड नंबर चार पर मरीज़ राम कुमार, निमोनिया के लिए भर्ती। पेनिसिलिन से एलर्जी है। रात में हालत बिगड़ रही है। "
         "हार्ट रेट 118, ऑक्सीजन सैचुरेशन 90 प्रतिशत, ब्लड प्रेशर 95 बटा 60, तापमान 38.6, रेस्पिरेटरी रेट 26। "
         "ऑक्सीजन चल रही है। सेफ्ट्रियाक्सोन 1 ग्राम आईवी रात 10 बजे दें। "
         "कृपया ध्यान रखें और ज़रूरत पड़ने पर डॉक्टर को बुलाएं।")
HINGLISH = ("Bed four par patient Ram Kumar, pneumonia ke liye admit. Penicillin se allergy hai. Condition deteriorating hai. "
            "Heart rate 118, oxygen saturation 90 percent, blood pressure 95 over 60, temperature 38.6, respiratory rate 26. "
            "Ceftriaxone 1 gram IV raat 10 baje dena. Please monitor closely aur doctor ko call karein.")


def test_detection():
    assert hindi.needs_normalising(HINDI) and hindi.needs_normalising(HINGLISH)
    assert not hindi.needs_normalising("Patient in bed four. Heart rate 80, please monitor.")


def test_devanagari_digits_and_clock_times():
    assert "10 pm" in hindi.normalise("रात १० बजे दें")
    assert "8 am" in hindi.normalise("सुबह आठ बजे")


def test_hindi_extraction_and_risk():
    out = sbar.summarise(HINDI)
    e = out["entities"]
    assert e["vitals"]["heart_rate"] == "118 bpm" and e["vitals"]["blood_pressure"] == "95/60 mmHg"
    assert e["allergies"] == ["Penicillin"]
    assert {m["name"].lower() for m in e["medications"]} == {"ceftriaxone", "oxygen"}
    rk = risk.assess(risk.parse_vitals(e["vitals"]), out["analysis_text"])
    assert rk["level"] == "high"
    assert any("deterioration" in x for x in rk["explanation"])


def test_original_words_are_kept_for_display():
    out = sbar.summarise(HINDI)
    shown = " ".join(s for v in out["sbar"].values() for s in v)
    assert "पेनिसिलिन" in shown and "penicillin" not in shown.lower()


def test_hinglish_allergy_is_not_the_word_hai():
    assert sbar.summarise(HINGLISH)["entities"]["allergies"] == ["Penicillin"]


def test_no_known_allergy_in_hindi():
    out = sbar.summarise("मरीज़ स्थिर है। कोई एलर्जी नहीं है। हार्ट रेट 76।")
    assert out["entities"]["allergies"] == ["No known drug allergies"]


def test_english_is_unchanged():
    out = sbar.summarise("Patient in bed four. Allergic to penicillin. Heart rate 118.")
    assert out["analysis_text"].startswith("Patient in bed four")
    assert out["entities"]["allergies"] == ["Penicillin"]


def test_grounding_check_understands_devanagari_digits():
    assert llm.check_grounding("हार्ट रेट ११८।", "heart rate 118") == []
    assert llm.check_grounding("हार्ट रेट ९०।", "heart rate 118")


def test_api_saves_hindi_handoff_as_high_risk(client, nurse):
    pid = client.get("/api/patients", headers=nurse).json()[0]["id"]
    r = client.post(f"/api/patients/{pid}/handoffs", headers=nurse, data={"transcript": HINDI, "language": "hi"})
    assert r.status_code == 201
    assert r.json()["risk"]["level"] == "high" and r.json()["transcript"] == HINDI


def test_spoken_hindi_number_words_after_vital_names():
    out = sbar.summarise("हार्ट रेट एक सौ चार, ऑक्सीजन सैचुरेशन चौरानवे प्रतिशत, ब्लड प्रेशर एक सौ आठ बटा सत्तर, "
                         "तापमान अड़तीस पॉइंट चार, रेस्पिरेटरी रेट बाईस।")
    v = out["entities"]["vitals"]
    assert v["heart_rate"] == "104 bpm" and v["spo2"] == "94%"
    assert v["blood_pressure"] == "108/70 mmHg" and v["temperature"] == "38.4°C" and v["respiratory_rate"] == "22 /min"


def test_number_words_are_not_converted_elsewhere():
    assert "give" in hindi.normalise("दवा दो बार दें") or "2" not in hindi.normalise("दवा दो बार दें")


def test_common_whisper_misspellings_are_recovered():
    out = sbar.summarise("मोक्सि सिलिन से अलरजी है। दिल की द्रकन एकसो चार।")
    assert out["entities"]["allergies"] == ["Amoxicillin"] and out["entities"]["vitals"]["heart_rate"] == "104 bpm"


def test_real_whisper_transcript_with_spelling_noise():
    t = ("बेट 5 पर मरीज मोहन लाल है। दिल की दधकन 104 है। एमोक्सिसिलिन से एलर्जी है। अक्सिजन स्तर 94 प्रतिषत, "
         "रक्त चाप 108 बटा 70, तापमान 38.4, रेस्पिरेटरी रेट 22, इंसुलिन दस युन।")
    e = sbar.summarise(t)["entities"]
    assert e["vitals"]["heart_rate"] == "104 bpm" and e["vitals"]["spo2"] == "94%"
    assert e["allergies"] == ["Amoxicillin"]
    assert e["medications"][0]["dose"] == "10 units"


def test_two_drugs_in_one_sentence_keep_their_own_doses():
    t = "सेफ्ट्रियाक्सोन 1 ग्राम आईवी रात 9 बजे दें और इंसुलिन 8 यूनिट सुबह 7 बजे दें।"
    meds = {m["name"]: m for m in sbar.summarise(t)["entities"]["medications"]}
    assert meds["Ceftriaxone"]["dose"] == "1 g" and meds["Ceftriaxone"]["timing"] == "9 pm"
    assert meds["Insulin"]["dose"] == "8 units" and meds["Insulin"]["timing"] == "7 am" and "route" not in meds["Insulin"]


def test_drug_class_allergy_in_hindi():
    assert sbar.summarise("सल्फा दवाओं से एलर्जी है।")["entities"]["allergies"] == ["Sulfa"]


def test_two_english_drugs_in_one_sentence():
    t = "Give ceftriaxone 1 g IV at 9 pm and insulin 8 units at 7 am."
    meds = {m["name"]: m for m in sbar.summarise(t)["entities"]["medications"]}
    assert meds["Ceftriaxone"]["dose"] == "1 g" and meds["Insulin"]["dose"] == "8 units"


def test_unsupported_detected_language_is_retried_as_hindi(monkeypatch):
    from types import SimpleNamespace as NS
    from app.services import stt
    calls = []

    class FakeModel:
        def transcribe(self, path, beam_size, language, initial_prompt):
            calls.append(language)
            lang = language or "th"
            return [NS(text="हार्ट रेट 96" if language == "hi" else "garbage")], NS(language=lang, language_probability=0.5)

    monkeypatch.setattr(stt, "_get_model", lambda: FakeModel())
    stt.set_transcriber(None)
    text, lang, _ = stt.transcribe_file("x.wav", None)
    assert calls == [None, "hi"] and text == "हार्ट रेट 96" and lang == "hi"
    calls.clear()
    stt.transcribe_file("x.wav", "en")           # an explicit choice is never overridden
    assert calls == ["en"]


def test_english_number_words_written_in_devanagari():
    """A real Whisper transcript where the numbers were spoken in English inside Hindi sentences."""
    t = ("पैनिसिलिन से एलर्जी है। हार्ट रेट वन वन तु, बलड प्रेश्षर वन रेट बता सेवंटी सिक्स, ताप्मान थाटी एट वन फोष, "
         "रेस्पिरेटरी रेट त्वेंटी, सेफ्ट्रिक्या क्या जोन वन ग्राम, अईवी राट तेन बजे दें।")
    e = sbar.summarise(t)["entities"]
    v = e["vitals"]
    assert v["heart_rate"] == "112 bpm" and v["blood_pressure"] == "118/76 mmHg"
    assert v["temperature"] == "38.4\u00b0C" and v["respiratory_rate"] == "20 /min"
    assert e["allergies"] == ["Penicillin"]
    m = e["medications"][0]
    assert (m["name"], m["dose"], m["route"], m["timing"]) == ("Ceftriaxone", "1 g", "IV", "10 pm")


def test_english_number_word_rules():
    n = hindi.normalise
    assert "heart rate 112" in n("हार्ट रेट वन वन टू")
    assert "blood pressure 120" in n("ब्लड प्रेशर वन ट्वेंटी बटा एटी")
    assert "temperature 37.2" in n("तापमान थर्टी सेवन पॉइंट टू")
