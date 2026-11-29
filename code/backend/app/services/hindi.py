"""Hindi and Hinglish support for the rule-based SBAR pipeline.

Approach: a glossary-based normaliser rewrites a Hindi (Devanagari) or Hinglish
(Hindi in Roman letters) handoff into canonical English clinical terms, so the
existing vital-sign, medication, allergy, SBAR and risk logic applies unchanged.
The nurse always sees and stores her ORIGINAL words; the normalised text is used
only for analysis (see sbar.summarise).

Honest limits: it is a vocabulary, not a translator. It knows the clinical terms
listed below. Unlisted drug names are not recognised and heavily mis-transcribed
speech cannot be recovered. Numbers are best written as digits by Whisper; spoken
Hindi number words (0-999, e.g. "एक सौ चार") are converted when they follow a
vital-sign name, but English number words written in Devanagari are not.
"""
from __future__ import annotations

import re
import unicodedata
from typing import Callable, List, Tuple, Union

DEV = "ऀ-ॿ"
_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")

NUMWORDS = {
    "एक": 1, "दो": 2, "तीन": 3, "चार": 4, "पांच": 5, "पाँच": 5, "छह": 6, "छः": 6, "छ": 6,
    "सात": 7, "आठ": 8, "नौ": 9, "दस": 10, "ग्यारह": 11, "बारह": 12,
    "ek": 1, "do": 2, "teen": 3, "char": 4, "paanch": 5, "panch": 5, "chhe": 6, "chhah": 6,
    "saat": 7, "aath": 8, "nau": 9, "das": 10, "gyarah": 11, "barah": 12,
}


def canon(s: str) -> str:
    """Normalise spelling variants: Devanagari digits, nukta, chandrabindu."""
    s = unicodedata.normalize("NFD", s).replace("़", "").replace("ँ", "ं")
    return unicodedata.normalize("NFC", s).translate(_DIGITS)


_NUM_ALT = "|".join(sorted((canon(k) for k in NUMWORDS), key=len, reverse=True))
_NUM = rf"(?:\d{{1,2}}|{_NUM_ALT})"


def _n(token: str) -> int:
    token = canon(token)
    return int(token) if token.isdigit() else NUMWORDS.get(token, NUMWORDS.get(token.lower(), 0))


Rule = Tuple["re.Pattern[str]", Union[str, Callable]]
_RULES: List[Rule] = []


def _wide(pattern: str) -> str:
    """\\w does not match Devanagari vowel signs, so suffix wildcards must include them."""
    return pattern.replace(r"\w*", rf"[{DEV}\w]*").replace(r"\w+", rf"[{DEV}\w]+")


def _add(pattern: str, repl: Union[str, Callable], flags: int = re.I) -> None:
    p = canon(_wide(pattern))
    _RULES.append((re.compile(rf"(?<![{DEV}\w])(?:{p})(?![{DEV}\w])", flags), repl))


def _add_raw(pattern: str, repl: Union[str, Callable], flags: int = re.I) -> None:
    _RULES.append((re.compile(canon(_wide(pattern)), flags), repl))


# ---- vital-sign words (longest phrases first) --------------------------------
_add(r"ऑक्सीजन\s*सैचुरेशन|ऑक्सिजन\s*सैचुरेशन|ऑक्सीजन\s*सेचुरेशन|ऑक्सिजन\s*सेचुरेशन|ऑक्सीजन\s*सैट\w*|"
     r"ऑक्सीजन\s*स्तर|ऑक्सीजन\s*लेवल|एस\s*पी\s*ओ\s*(?:2|टू|दो)|स्पो\s*(?:2|टू|दो)|सैचुरेशन|सेचुरेशन|"
     r"oxygen\s*level", "oxygen saturation")
_add(r"हार्ट\s*रेट|हृदय\s*गति|दिल\s*की\s*[\u0900-\u097F]{0,5}कन|धड़कन|पल्स(?:\s*रेट)?|नब्ज़?|pulse\s*rate", "heart rate")
_add(r"ब्लड\s*प्रेशर|ब्लड\s*प्रैशर|ब्लड\s*प्रेसर|बी\s*पी|रक्तचाप|रक्त\s*चाप", "blood pressure")
_add(r"रेस्पिरेटरी\s*रेट|रेस्पिरेशन\s*रेट|रेस्पायरेटरी\s*रेट|सांस\s*की\s*दर|सांस\s*दर|श्वसन\s*दर|"
     r"सांस\s*की\s*गति|आर\s*आर|saans\s*ki\s*dar", "respiratory rate")
_add(r"तापमान|टेम्परेचर|टेंपरेचर|बुखार|ताप|bukhar|tapman", "temperature")
_add(r"ब्लड\s*शुगर|शुगर", "blood sugar")
_add(r"बटा|बाय|bata", "over")
_add(r"प्रतिशत|परसेंट|पर्सेंट|फीसदी|प्रतिशत|pratishat", "percent")
_add(r"डिग्री\s*सेल्सियस|सेल्सियस", "°C")
_add(r"डिग्री\s*फारेनहाइट|डिग्री\s*फॉरेनहाइट|फारेनहाइट|फॉरेनहाइट", "°F")
_add(r"डिग्री", "degrees")

# ---- oxygen therapy, drugs ---------------------------------------------------
_add(r"ऑक्सीजन\s*(?:चल\w*|चालू|लगा\w*|दी\s*जा\w*|पर)|ऑक्सिजन\s*(?:चल\w*|चालू|लगा\w*|दी\s*जा\w*|पर)", "on oxygen")
_add(r"ऑक्सीजन|ऑक्सिजन|ओक्सीजन", "oxygen")

_DRUGS = {
    "penicillin": r"पेनिसिलिन|पेनिसिलीन", "paracetamol": r"पैरासिटामोल|पेरासिटामोल|पैरासीटामोल|पैरासिटामॉल|क्रोसिन",
    "ceftriaxone": r"सेफ्ट्रियाक्सोन|सेफ्ट्रिएक्सोन|सेफ्ट्राइएक्सोन|सेफ्ट्रायक्सोन|सेफट्रियाक्सोन|सेफ्ट्रिऐक्सोन",
    "amoxicillin": r"एमोक्सिसिलिन|अमोक्सिसिलिन|एमोक्सीसिलिन", "azithromycin": r"एज़िथ्रोमाइसिन|एजिथ्रोमाइसिन|अज़िथ्रोमाइसिन",
    "insulin": r"इंसुलिन|इन्सुलिन", "metformin": r"मेटफॉर्मिन|मेटफोर्मिन", "aspirin": r"एस्पिरिन|एस्प्रिन|ऐस्पिरिन",
    "heparin": r"हेपरिन|हीपैरिन", "warfarin": r"वारफेरिन|वार्फरिन", "furosemide": r"फ्यूरोसेमाइड|फ्रूसेमाइड|लेसिक्स",
    "morphine": r"मॉर्फिन|मार्फिन", "tramadol": r"ट्रामाडोल|ट्रैमाडोल", "ondansetron": r"ओंडेनसेट्रॉन|ओनडेनसेट्रोन|ओंडानसेट्रॉन",
    "pantoprazole": r"पैंटोप्राज़ोल|पेंटोप्राज़ोल|पैंटोप्राजोल|पेंटाप्राज़ोल|पैंटाप्रोज़ोल", "omeprazole": r"ओमेप्राज़ोल|ओमेप्राजोल",
    "dexamethasone": r"डेक्सामेथासोन|डेक्सामैथासोन", "salbutamol": r"सालब्यूटामोल|सैलब्यूटामोल|साल्बुटामोल",
    "ibuprofen": r"आइबुप्रोफेन|इबुप्रोफेन|ब्रूफेन", "metronidazole": r"मेट्रोनिडाज़ोल|मेट्रोनिडाजोल",
    "vancomycin": r"वैनकोमाइसिन|वैंकोमाइसिन", "atorvastatin": r"एटोरवास्टेटिन|एटोरवास्टैटिन",
    "amlodipine": r"एम्लोडिपिन|एमलोडिपिन|अम्लोडिपिन", "hydrocortisone": r"हाइड्रोकॉर्टिसोन|हाइड्रोकोर्टिसोन",
    "prednisolone": r"प्रेडनिसोलोन", "saline": r"सलाइन|नॉर्मल\s*सलाइन", "dextrose": r"डेक्सट्रोज़|डेक्सट्रोज",
    "antibiotics": r"एंटीबायोटिक्स?|एंटी\s*बायोटिक", "sulfa": r"सल्फा|सल्फोनामाइड", "fentanyl": r"फेंटानिल|फेंटेनिल",
}
for _en, _hi in _DRUGS.items():
    _add(_hi, _en)

_add(r"मिलीग्राम|मि\.?\s*ग्रा\.?|मिग्रा", "mg")
_add(r"ग्राम|ग्रा\.?", "g")
_add(r"मिलीलीटर|मिली|एमएल", "ml")
_add(r"यूनिट्?स?", "units")
_add(r"गोली|टैबलेट|टेबलेट", "tablet")
_add(r"आई\s*वी|इंट्रा\s*वीनस|इंट्रावीनस|नस\s*(?:से|में)", "IV")
_add(r"आई\s*एम|मांसपेशी\s*में", "IM")
_add(r"मुंह\s*से|मुँह\s*से|ओरल|ओरली", "orally")
_add(r"इंजेक्शन", "injection")

# ---- time and frequency ------------------------------------------------------
def _clock(m: "re.Match[str]") -> str:
    period, n = canon(m.group(1)).lower(), _n(m.group(2))
    if not 1 <= n <= 12:
        return m.group(0)
    if period in ("सुबह", "subah", "savere", "सवेरे"):
        suffix = "am"
    elif period in ("शाम", "shaam", "दोपहर", "dopahar"):
        suffix = "pm"
    else:                                   # रात / raat
        suffix = "pm" if n >= 6 else "am"
    return f"{n} {suffix}"


_add_raw(rf"(?<![{DEV}\w])(रात|सुबह|सवेरे|शाम|दोपहर|raat|subah|shaam|dopahar)\s*(?:में\s*|को\s*|ko\s*|mein\s*)?"
         rf"({_NUM})\s*(?:बजे|baje)(?![{DEV}\w])", _clock)
_add_raw(rf"(?<![{DEV}\w])हर\s*({_NUM})\s*घंटे(?![{DEV}\w])", lambda m: f"every {_n(m.group(1))} hours")
_add_raw(rf"\bevery\s*({_NUM})\s*ghante\b", lambda m: f"every {_n(m.group(1))} hours")
_FREQ = {1: "once", 2: "twice", 3: "three times", 4: "four times"}
_add_raw(rf"(?<![{DEV}\w])दिन\s*में\s*({_NUM})\s*बार(?![{DEV}\w])",
         lambda m: f"{_FREQ.get(_n(m.group(1)), 'several times')} a day")
_add(r"रात\s*भर|रात\s*में|रात\s*को", "overnight")
_add(r"सुबह", "morning")
_add(r"शाम", "evening")

# ---- allergies (before generic words) ---------------------------------------
_NKDA = "no known drug allergies"
_add_raw(r"(?:कोई\s*(?:ज्ञात\s*|दवा\s*)?)?एलर्जी\s*(?:नहीं|नही)(?:\s*है)?|कोई\s*(?:ज्ञात\s*|दवा\s*)?एलर्जी\s*नहीं", _NKDA)
_add_raw(r"\bkoi\s*(?:known\s*|drug\s*)?allergy\s*nahi(?:n)?(?:\s*hai)?\b|\ballergy\s*nahi(?:n)?(?:\s*hai)?\b", _NKDA)
_add_raw(rf"([A-Za-z][A-Za-z\-]+)\s*(?:दवा[\u0900-\u097F]{{0,6}})\s*से\s*(?:एलर्जी|ऐलर्जी|एलर्जिक)(?:\s*(?:है|हैं))?", r"allergic to \1")
_add_raw(rf"([A-Za-z][A-Za-z\-]+)\s*(?:से\s*|की\s*)?(?:एलर्जी|ऐलर्जी|एलर्जिक)(?:\s*(?:है|हैं))?", r"allergic to \1")
_add_raw(rf"([{DEV}]{{2,25}}?)\s*(?:दवा[\u0900-\u097F]{{0,6}})\s*से\s*(?:एलर्जी|ऐलर्जी|एलर्जिक)(?:\s*(?:है|हैं))?", r"allergic to \1")
_add_raw(rf"([{DEV}]{{2,25}})\s*से\s*(?:एलर्जी|ऐलर्जी|एलर्जिक)(?:\s*(?:है|हैं))?", r"allergic to \1")
_add_raw(r"\b([A-Za-z][A-Za-z\-]+)\s+se\s+allergy(?:\s+(?:hai|hain))?\b", r"allergic to \1")

# ---- situation / background / assessment / plan cues -------------------------
_add(r"बेड\s*नंबर|बेड\s*नम्बर|बेड|बिस्तर", "bed")
_add(r"भर्ती|admit", "admitted")
_add(r"मरीज़?|पेशेंट|पेशेन्ट|रोगी|mareez|mariz", "patient")
_add(r"वार्ड", "ward")
_add(r"कमरा", "room")
_add(r"निमोनिया|न्यूमोनिया", "pneumonia")
_add(r"डेंगू", "dengue")
_add(r"मधुमेह|डायबिटीज", "diabetes")
_add(r"हाई\s*बीपी|उच्च\s*रक्तचाप|हाइपरटेंशन", "hypertension")
_add(r"इतिहास|हिस्ट्री", "history of")
_add(r"पहले\s*से|pehle\s*se", "previously")
_add(r"पोस्ट\s*ऑप", "post-op")
_add(r"सर्जरी|ऑपरेशन", "surgery")

_add(r"हालत\s*(?:बिगड|खराब)\w*(?:\s*(?:रही|रहा|रहे))?|तबीयत\s*बिगड\w*|बिगड\w*|बदतर|"
     r"haalat\s*kharab\w*|halat\s*kharab\w*|tabiyat\s*bigad\w*|bigad\w*", "deteriorating")
_add(r"तबीयत\s*खराब\w*|tabiyat\s*kharab\w*", "unwell")
_add(r"हालत\s*गंभीर|गंभीर", "unstable")
_add(r"स्थिर|स्टेबल", "stable")
_add(r"सुधर\w*|बेहतर", "improving")
_add(r"होश\s*में|सतर्क|अलर्ट", "alert")
_add(r"बेहोश\w*|होश\s*नहीं|behosh", "unresponsive")
_add(r"सुस्त|उनींदा", "drowsy")
_add(r"सांस\s*फूल\w*|सांस\s*लेने\s*में\s*(?:तकलीफ|दिक्कत|परेशानी)|सांस\s*की\s*तकलीफ|saans\s*phool\w*", "shortness of breath")
_add(r"सीने\s*में\s*दर्द|seene\s*mein\s*dard", "chest pain")
_add(r"खून\s*बह\w*|रक्तस्राव|ब्लीडिंग", "bleeding")

_add_raw(r"डॉक्टर\s*को\s*(?:तुरंत\s*|जल्दी\s*)?(?:बुला\w*|कॉल\s*कर\w*|फोन\s*कर\w*|बता\w*|सूचित\s*कर\w*|दिखा\w*)", "call the doctor")
_add_raw(r"\bdoctor\s*ko\s*(?:turant\s*|jaldi\s*)?(?:bula\w*|call\s*kar\w*|bata\w*|inform\s*kar\w*)", "call the doctor")
_add(r"डॉक्टर", "doctor")
_add(r"और|aur", "and")
_add(r"कृपया|प्लीज़?|kripya", "please")
_add(r"ध्यान\s*रख\w*|निगरानी\s*रख\w*|नज़र\s*रख\w*|मॉनिटर\s*कर\w*|मॉनिटर|"
     r"dhyan\s*rakh\w*|nigrani\s*rakh\w*|nazar\s*rakh\w*|monitor\s*kar\w*", "monitor")
_add(r"जारी\s*रख\w*|चालू\s*रख\w*|कंटिन्यू\s*कर\w*|jaari\s*rakh\w*|continue\s*kar\w*", "continue")
_add(r"चेक\s*कर\w*|check\s*kar\w*", "check")
_add(r"सूचित\s*कर\w*", "inform")
_add(r"बुला\w*", "call")
_add(r"दे\s*दें|दें|देना|दीजिए|दीजिये|दे\s*दीजिए|लगाएं|लगाना|dena|dein|de\s*dein|dijiye|dijiyega",
     "should give")


# ---- Whisper spelling variants (applied before the glossary) ----------------
_SPELL = [
    ("अक्सिजन", "ऑक्सीजन"), ("आक्सीजन", "ऑक्सीजन"), ("ऑक्सिजन", "ऑक्सीजन"), ("ओक्सीजन", "ऑक्सीजन"),
    ("स्थर", "स्तर"), ("प्रतीषत", "प्रतिशत"), ("परतिशत", "प्रतिशत"), ("प्रतिसत", "प्रतिशत"),
    ("ताप्मान", "तापमान"), ("तापमान", "तापमान"), ("द्रकन", "धड़कन"), ("चाएप", "चाप"), ("चाप", "चाप"),
    ("दाईवेटीज", "डायबिटीज"), ("डाइबिटीज", "डायबिटीज"), ("दाईबिटीज", "डायबिटीज"), ("डायबीटीज", "डायबिटीज"),
    ("एम अक्सिलिन", "एमोक्सिसिलिन"), ("मोक्सि सिलिन", "एमोक्सिसिलिन"), ("अमोक्सी सिलिन", "एमोक्सिसिलिन"),
    ("अक्सिलिन", "एमोक्सिसिलिन"), ("अमॉक्सिसिलिन", "एमोक्सिसिलिन"), ("एमॉक्सिसिलिन", "एमोक्सिसिलिन"),
    ("अलरजी", "एलर्जी"), ("अलर्जी", "एलर्जी"), ("एलरजी", "एलर्जी"),
    ("बेट ", "बेड "), ("बलड", "ब्लड"), ("सैटूरेशन", "सैचुरेशन"), ("सेट्रिक्या जोन", "सेफ्ट्रियाक्सोन"), ("सेट्रिक्सोन", "सेफ्ट्रियाक्सोन"), ("सेफ्ट्रिक्सोन", "सेफ्ट्रियाक्सोन"), ("सेफ्ट्रियाजोन", "सेफ्ट्रियाक्सोन"), ("उनट", "यूनिट"), ("सुभा", "सुबह"), ("साथ बजे", "सात बजे"), ("भिगड", "बिगड"), ("डुक्तर", "डॉक्टर"), ("आईवे", "आईवी"), ("गंते", "घंटे"), ("निग्रानी", "निगरानी"), ("इन्सुलिन", "इंसुलिन"), ("क्रिया हर", "कृपया हर"), ("तक्लीफ", "तकलीफ"), ("प्रतिषत", "प्रतिशत"), ("दाईबीटीज", "डायबिटीज"), ("तब्यत", "तबीयत"), ("तबीअत", "तबीयत"), ("तभीद", "तबीयत"), ("तबियत", "तबीयत"), ("मरीज", "मरीज़"),
    ("प्रेश्षर", "प्रेशर"), ("प्रेषर", "प्रेशर"), ("साचुरेशिन", "सैचुरेशन"), ("साचुरेशन", "सैचुरेशन"), ("अख्सिजन", "ऑक्सीजन"),
    ("सेफ्ट्रिक्या क्या जोन", "सेफ्ट्रियाक्सोन"), ("तिक्या जोन", "सेफ्ट्रियाक्सोन"), ("अईवी", "आईवी"), ("राट", "रात"), ("पैनिसिलिन", "पेनिसिलिन"), ("बलड", "ब्लड"), ("वन रेट बता", "वन एटीन बटा"), ("तेन बजे", "10 बजे"), ("टेन बजे", "10 बजे"),
]
_SPELL = [(canon(a), canon(b)) for a, b in _SPELL]

# ---- Hindi number words 1-99 (every one is irregular) -----------------------
_UNITS = {
    "शून्य": 0, "एक": 1, "दो": 2, "तीन": 3, "चार": 4, "पांच": 5, "पाँच": 5, "छह": 6, "छः": 6, "छ": 6, "सात": 7,
    "आठ": 8, "नौ": 9, "दस": 10, "ग्यारह": 11, "बारह": 12, "तेरह": 13, "चौदह": 14, "पंद्रह": 15, "पन्द्रह": 15,
    "सोलह": 16, "सत्रह": 17, "अठारह": 18, "उन्नीस": 19, "बीस": 20, "इक्कीस": 21, "बाईस": 22, "तेईस": 23,
    "चौबीस": 24, "पच्चीस": 25, "छब्बीस": 26, "सत्ताईस": 27, "अट्ठाईस": 28, "अठाईस": 28, "उनतीस": 29, "तीस": 30,
    "इकतीस": 31, "बत्तीस": 32, "तैंतीस": 33, "चौंतीस": 34, "पैंतीस": 35, "छत्तीस": 36, "सैंतीस": 37,
    "अड़तीस": 38, "अड़तिस": 38, "उनतालीस": 39, "चालीस": 40, "इकतालीस": 41, "बयालीस": 42, "तैंतालीस": 43,
    "चौवालीस": 44, "चवालीस": 44, "पैंतालीस": 45, "छियालीस": 46, "सैंतालीस": 47, "अड़तालीस": 48, "उनचास": 49,
    "पचास": 50, "इक्यावन": 51, "बावन": 52, "तिरपन": 53, "चौवन": 54, "पचपन": 55, "छप्पन": 56, "सत्तावन": 57,
    "अट्ठावन": 58, "अठावन": 58, "उनसठ": 59, "साठ": 60, "इकसठ": 61, "बासठ": 62, "तिरसठ": 63, "चौंसठ": 64,
    "पैंसठ": 65, "छियासठ": 66, "सड़सठ": 67, "अड़सठ": 68, "उनहत्तर": 69, "सत्तर": 70, "इकहत्तर": 71, "बहत्तर": 72,
    "तिहत्तर": 73, "चौहत्तर": 74, "पचहत्तर": 75, "छिहत्तर": 76, "सतहत्तर": 77, "अठहत्तर": 78, "उनासी": 79,
    "अस्सी": 80, "इक्यासी": 81, "बयासी": 82, "तिरासी": 83, "चौरासी": 84, "पचासी": 85, "छियासी": 86, "सत्तासी": 87,
    "अट्ठासी": 88, "नवासी": 89, "नब्बे": 90, "इक्यानवे": 91, "बानवे": 92, "तिरानवे": 93, "चौरानवे": 94,
    "पंचानवे": 95, "छियानवे": 96, "सत्तानवे": 97, "अट्ठानवे": 98, "निन्यानवे": 99,
}
# English number words as Whisper writes them in Devanagari when a nurse says the numbers in English
_EN_DIGITS = {"जीरो": 0, "ज़ीरो": 0, "वन": 1, "टू": 2, "तु": 2, "टु": 2, "थ्री": 3, "फोर": 4, "फॉर": 4, "फोष": 4,
              "फाइव": 5, "फाईव": 5, "सिक्स": 6, "सेवन": 7, "एट": 8, "एइट": 8, "नाइन": 9, "नाईन": 9}
_EN_OTHER = {"टेन": 10, "तेन": 10, "इलेवन": 11, "ट्वेल्व": 12, "थर्टीन": 13, "फोर्टीन": 14, "फिफ्टीन": 15, "सिक्सटीन": 16,
             "सेवंटीन": 17, "एटीन": 18, "नाइनटीन": 19, "ट्वेंटी": 20, "त्वेंटी": 20, "थर्टी": 30, "थाटी": 30, "फोर्टी": 40,
             "फिफ्टी": 50, "सिक्सटी": 60, "सेवंटी": 70, "सेवेंटी": 70, "एटी": 80, "नाइंटी": 90, "नाइनटी": 90}
_UNITS.update(_EN_DIGITS); _UNITS.update(_EN_OTHER)
_HUNDRED = {"सौ": 100, "सो": 100, "हंड्रेड": 100}
_FUSED = {"एकसो": (1, 100), "एकसौ": (1, 100), "दोसौ": (2, 100), "दोसो": (2, 100), "डेढ़सौ": (1.5, 100)}
_U = {canon(k): v for k, v in _UNITS.items()}
_ENG = {canon(k) for k in _EN_DIGITS}
_F = {canon(k): v for k, v in _FUSED.items()}
_H = {canon(k) for k in _HUNDRED}
_NW = sorted(set(_U) | set(_F) | _H | {canon("डेढ़")}, key=len, reverse=True)
_NW_ALT = "|".join(re.escape(w) for w in _NW)
_NW_TOKEN = rf"(?<![{DEV}\w])(?:{_NW_ALT})(?![{DEV}\w])"
_DEC = r"(?:पॉइंट|प्वाइंट|पॉइन्ट|दशमलव)"
_LABELS = r"(?:heart rate|blood pressure|temperature|oxygen saturation|respiratory rate|blood sugar|over)"
_PHRASE = re.compile(
    rf"(?P<label>{_LABELS})\s+(?P<num>(?:{_NW_TOKEN}\s*)+)(?:(?P<dec>{canon(_DEC)})\s*(?P<frac>(?:{_NW_TOKEN}\s*)+))?")


def _value(tokens: List[str]) -> int:
    """Value of a spoken number 0-999: 'एक सौ चार' -> 104, 'चौरानवे' -> 94."""
    if len(tokens) >= 2 and all(t in _ENG for t in tokens):
        return int("".join(str(_U[t]) for t in tokens))          # "वन वन टू" read digit by digit -> 112
    if len(tokens) >= 2 and tokens[0] == canon("वन") and all(t in _U for t in tokens[1:]) and not any(t in _H for t in tokens):
        rest = _value(tokens[1:])
        if 10 <= rest <= 99:
            return 100 + rest                                  # "वन एटीन" -> 118, "वन ट्वेंटी" -> 120
    flat: List[float] = []
    for t in tokens:
        if t in _F:
            flat.extend(_F[t])
        elif t in _H:
            flat.append(100)
        elif t == canon("डेढ़"):
            flat.append(1.5)
        else:
            flat.append(_U[t])
    if 100 in flat:
        k = flat.index(100)
        mult = sum(flat[:k]) or 1
        return int(mult * 100 + sum(flat[k + 1:]))
    return int(sum(flat))


_UNIT_EN = {"युनिट": "units", "यूनिट": "units", "यून": "units", "युन": "units",
            "मिलीग्राम": "mg", "मिग्रा": "mg", "ग्राम": "g"}
_DOSE_PHRASE = re.compile(
    rf"(?P<num>(?:{_NW_TOKEN}\s*)+)(?P<unit>{'|'.join(canon(u) for u in sorted(_UNIT_EN, key=len, reverse=True))})(?![{DEV}\w])")


def _dose(m: "re.Match[str]") -> str:
    toks = re.findall(_NW_TOKEN, m.group("num"))
    return f"{_value(toks)} {_UNIT_EN[next(k for k in _UNIT_EN if canon(k) == m.group('unit'))]}"


_TENS = {canon(k) for k, v in _EN_OTHER.items() if 20 <= v <= 90}


def _english_temperature(toks: List[str]):
    """'थाटी एट वन फोष' (thirty-eight, one, four): Whisper often hears 'point' as a word. A temperature is
    two digits, so keep the first tens+units number and read the last remaining digit as the decimal."""
    for i, t in enumerate(toks):
        if t in _TENS and i + 1 < len(toks) and toks[i + 1] in _ENG:
            rest = toks[i + 2:]
            if rest and all(r in _ENG for r in rest):
                return f"{_U[t] + _U[toks[i + 1]]}.{_U[rest[-1]]}"
    return None


def _numbers(m: "re.Match[str]") -> str:
    toks = re.findall(_NW_TOKEN, m.group("num"))
    if m.group("label") == "temperature" and not m.group("dec"):
        t = _english_temperature(toks)
        if t:
            return f"temperature {t} "
    value = str(_value(toks))
    if m.group("dec"):
        digits = "".join(str(_U[t]) for t in re.findall(_NW_TOKEN, m.group("frac")) if t in _U and _U[t] < 10)
        if digits:
            value += "." + digits
    return f"{m.group('label')} {value} "


def has_devanagari(text: str) -> bool:
    return bool(re.search(rf"[{DEV}]", text or ""))


_HINGLISH_MARKERS = re.compile(
    r"\b(?:hai|hain|nahi|nahin|karein|kijiye|dein|dena|baje|raha|rahi|rahe|mareez|aur|ke\s+liye|"
    r"bata|raat|subah|shaam|dhyan|nazar|bulayein|bigad\w*)\b", re.I)


def needs_normalising(text: str) -> bool:
    """True for Devanagari text, or Roman text with at least two Hinglish markers."""
    if has_devanagari(text):
        return True
    return len({m.group(0).lower() for m in _HINGLISH_MARKERS.finditer(text or "")}) >= 2


def normalise(text: str) -> str:
    """Rewrite Hindi/Hinglish clinical terms into canonical English for analysis."""
    out = canon(text or "").replace("।", ".").replace("॥", ".")
    for variant, standard in _SPELL:
        out = out.replace(variant, standard)
    out = _DOSE_PHRASE.sub(_dose, out)               # "दस यूनिट" -> "10 units"
    for pattern, repl in _RULES:
        out = pattern.sub(repl, out)
    out = _PHRASE.sub(_numbers, out)                 # spoken numbers after a vital-sign label
    return re.sub(r"[ \t]+", " ", out).strip()
