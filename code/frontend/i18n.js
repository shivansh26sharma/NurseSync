/* Interface language (English / Hindi). Only the interface is translated: patient names, diagnoses and the
   words a nurse recorded are shown exactly as stored. To add a language, add one more block to I18N and one
   <option> to langPicker(). Text produced by the server (risk reasons, timeline lines, errors) is translated
   in tSrv(); anything it does not recognise is shown unchanged. */
const I18N = {
  en: {
    tagline: 'Speak. Sync. Care.', email: 'Email', password: 'Password', login: 'Login', 'login.note': 'Demo accounts are created by python -m app.seed.',
    'nav.dashboard': 'Dashboard', 'nav.patients': 'Patients', 'nav.assignments': 'Assignments', 'nav.audit': 'Audit log',
    'aud.title': 'Audit log', 'aud.sub': 'A record of who signed in, which patients were opened, which handoffs were saved and what administrators changed. Newest first.', 'aud.time': 'Time', 'aud.user': 'User', 'aud.action': 'Action', 'aud.target': 'Target', 'aud.detail': 'Details', 'aud.all': 'All actions', 'aud.empty': 'No entries yet.',
    'act.login': 'Signed in', 'act.login.failed': 'Failed sign-in', 'act.patient.view': 'Opened patient', 'act.handoff.create': 'Saved handoff', 'act.audio.play': 'Played audio', 'act.patient.assign': 'Changed patient assignment', 'act.nurse.wards': 'Changed nurse wards', 'act.user.create': 'Created user', signout: 'Sign out',
    'role.nurse': 'nurse', 'role.doctor': 'doctor', 'role.admin': 'admin', 'lang.label': 'Language',
    'dash.hello': 'Hello, {name}', 'dash.sub': "Here's what's happening on your ward today.", 'dash.patients': 'Patients', 'dash.critical': 'High-risk patients',
    'dash.pending': 'Pending handoffs', 'dash.pendingWin': 'No handoff in {h} h', 'dash.today': 'Handoffs today', 'dash.recent': 'Recent handoffs',
    'dash.none': 'No handoffs recorded yet — open a patient to record one.', 'dash.complete': '{n}% complete', loading: 'Loading…',
    'pts.title': 'Patients', 'pts.sub': 'The patients you are responsible for.', 'pts.search': 'Search patient by name...', 'pts.none': 'No patients found.', bed: 'Bed {n}',
    'p.age': 'Age', 'p.wardbed': 'Ward / Bed', 'p.doctor': 'Doctor', 'p.dx': 'Diagnosis', 'p.nurses': 'Nurses', 'p.allergies': 'Allergies: {a}', 'p.noallergy': 'No allergies recorded',
    'rec.start': '🎤 Record Handoff', 'rec.stop': '⏹ Stop Recording', 'rec.type': 'Type instead', 'rec.langtitle': 'Language spoken in the handoff',
    'rv.title': 'New handoff — review and edit before saving', 'rv.ph': 'Transcript appears here…', 'rv.save': 'Save handoff', 'rv.discard': 'Discard', 'rv.ai': 'Draft AI summary',
    'rv.aiNote': 'AI-drafted summary — edit or delete before saving. Check every number and drug name.', 'rv.preview': 'Structured SBAR preview appears here.',
    'cur.title': 'Current status', 'cur.vitals': 'Latest vitals', 'cur.meds': 'Medications mentioned', 'ask.title': 'Ask about this patient',
    'ask.ph': 'e.g. What is the patient allergic to? What is planned overnight?', 'ask.btn': 'Ask', 'ask.search': 'Searching…', 'ask.from': 'From handoff {s}',
    'tl.title': 'Patient timeline', 'hist.title': 'Handoff history', 'hist.none': 'No saved handoffs yet.', 'audio.unavail': 'Audio could not be loaded.', 'hist.by': 'by {name}', 'hist.orig': 'Original transcript',
    'ai.summary': 'AI summary', 'ai.reviewed': '{m}, nurse-reviewed',
    'risk.score': 'Risk score', 'risk.note': 'Rule-based early-warning score, not clinically validated.', 'risk.none': 'No risk assessment yet — record a handoff.',
    'vit.hr': 'Heart rate', 'vit.rr': 'Resp. rate', 'vit.spo2s': 'SpO₂', 'vit.temp': 'Temp', 'vit.bp': 'BP', 'vit.none': 'No vitals recorded yet.', 'meds.none': 'No medications mentioned yet.', 'tl.none': 'No events yet.',
    'sbar.situation': 'SITUATION', 'sbar.background': 'BACKGROUND', 'sbar.assessment': 'ASSESSMENT', 'sbar.recommendation': 'RECOMMENDATION', 'sbar.none': 'Not stated in this handoff.',
    'sbar.complete': 'Handoff completeness: {n}%', 'sbar.missing': 'Missing: {m}', 'sbar.novitals': 'No vital signs detected - check the transcript for numbers',
    'sbar.notdet': 'Not detected: {list} - check the transcript if these were said', 'sbar.allergy': 'Allergy: {a}',
    'lvl.high': 'HIGH RISK', 'lvl.medium': 'MONITOR', 'lvl.low': 'STABLE', 'lvl.unknown': 'NOT ASSESSED', 'lvl.none': 'PENDING HANDOFF',
    'st.recording': 'Recording… speak the handoff, then click Stop.', 'st.mic': 'Microphone access denied or unavailable. Use "Type instead", or open this page via localhost/HTTPS.',
    'st.transcribing': 'Transcribing…', 'st.transcribed': 'Transcribed — review and edit, then save.', 'st.tfail': 'Transcription failed: {e}', 'st.typehint': 'Type or paste the handoff, then save.',
    'st.saved': 'Handoff saved.', 'st.savefail': 'Could not save: {e}', 'st.aiwait': 'Drafting summary with the local model…', 'st.aidone': 'Summary drafted - review it before saving.', 'st.aifail': 'AI summary unavailable: {e}',
    'adm.title': 'Assignments', 'adm.sub': 'Which doctor and which nurses look after each patient. Nurses are assigned to wards and cover every patient on those wards; a doctor sees only their own patients.',
    'adm.patients': 'Patients', 'adm.nursesTitle': 'Nurses and their wards', 'adm.doctors': 'Doctors', 'adm.patient': 'Patient', 'adm.wardbed': 'Ward / bed', 'adm.doctor': 'Doctor',
    'adm.nursesOn': 'Nurses on this ward', 'adm.nurse': 'Nurse', 'adm.assigned': 'Assigned wards', 'adm.covered': 'Patients covered', 'adm.save': 'Save', 'adm.noNurse': 'No nurse assigned',
    'adm.none': 'None', 'adm.noPatients': 'No patients', 'adm.docUpd': 'Doctor updated.', 'adm.wardUpd': 'Ward updated.', 'adm.nurseSaved': 'Nurse assignment saved.',
    'lang.en': 'English', 'lang.hi': 'Hindi', 'lang.pa': 'Punjabi', 'lang.ta': 'Tamil', 'lang.te': 'Telugu', 'lang.bn': 'Bengali',
    'ev.handoff': 'handoff', 'ev.vitals': 'vitals', 'ev.medication': 'medication', 'ev.allergy': 'allergy', 'ev.risk': 'risk', 'ev.admission': 'admission',
    'tl.handoffRec': 'Handoff recorded by {name} (completeness {n}%)', 'tl.vitalsRec': 'Vitals recorded: {list}', 'tl.med': 'Medication:', 'tl.allergy': 'Allergy noted: {a}',
    'tl.admitted': 'Admitted: {d}', 'tl.riskChange': 'Risk level {a} -> {b} (score {n})', 'tl.noDx': 'no diagnosis recorded'
  },
  hi: {
    tagline: 'बोलिए। साझा कीजिए। देखभाल कीजिए।', email: 'ईमेल', password: 'पासवर्ड', login: 'लॉग इन', 'login.note': 'डेमो खाते python -m app.seed से बनते हैं।',
    'nav.dashboard': 'डैशबोर्ड', 'nav.patients': 'मरीज़', 'nav.assignments': 'असाइनमेंट', 'nav.audit': 'ऑडिट लॉग',
    'aud.title': 'ऑडिट लॉग', 'aud.sub': 'किसने साइन इन किया, कौन-से मरीज़ खोले गए, कौन-से हैंडऑफ़ सेव हुए और एडमिन ने क्या बदला, इसका रिकॉर्ड। सबसे नया ऊपर।', 'aud.time': 'समय', 'aud.user': 'उपयोगकर्ता', 'aud.action': 'कार्रवाई', 'aud.target': 'विषय', 'aud.detail': 'विवरण', 'aud.all': 'सभी कार्रवाइयाँ', 'aud.empty': 'अभी कोई प्रविष्टि नहीं।',
    'act.login': 'साइन इन किया', 'act.login.failed': 'साइन इन विफल', 'act.patient.view': 'मरीज़ खोला', 'act.handoff.create': 'हैंडऑफ़ सेव किया', 'act.audio.play': 'ऑडियो चलाया', 'act.patient.assign': 'मरीज़ का असाइनमेंट बदला', 'act.nurse.wards': 'नर्स के वार्ड बदले', 'act.user.create': 'उपयोगकर्ता बनाया', signout: 'साइन आउट',
    'role.nurse': 'नर्स', 'role.doctor': 'डॉक्टर', 'role.admin': 'एडमिन', 'lang.label': 'भाषा',
    'dash.hello': 'नमस्ते, {name}', 'dash.sub': 'आज आपके वार्ड में क्या चल रहा है।', 'dash.patients': 'मरीज़', 'dash.critical': 'उच्च-जोखिम मरीज़',
    'dash.pending': 'लंबित हैंडऑफ़', 'dash.pendingWin': '{h} घंटे में कोई हैंडऑफ़ नहीं', 'dash.today': 'आज के हैंडऑफ़', 'dash.recent': 'हाल के हैंडऑफ़',
    'dash.none': 'अभी तक कोई हैंडऑफ़ दर्ज नहीं — हैंडऑफ़ दर्ज करने के लिए किसी मरीज़ को खोलें।', 'dash.complete': '{n}% पूर्ण', loading: 'लोड हो रहा है…',
    'pts.title': 'मरीज़', 'pts.sub': 'वे मरीज़ जिनकी ज़िम्मेदारी आपकी है।', 'pts.search': 'नाम से मरीज़ खोजें...', 'pts.none': 'कोई मरीज़ नहीं मिला।', bed: 'बेड {n}',
    'p.age': 'आयु', 'p.wardbed': 'वार्ड / बेड', 'p.doctor': 'डॉक्टर', 'p.dx': 'निदान', 'p.nurses': 'नर्सें', 'p.allergies': 'एलर्जी: {a}', 'p.noallergy': 'कोई एलर्जी दर्ज नहीं',
    'rec.start': '🎤 हैंडऑफ़ रिकॉर्ड करें', 'rec.stop': '⏹ रिकॉर्डिंग रोकें', 'rec.type': 'इसके बजाय टाइप करें', 'rec.langtitle': 'हैंडऑफ़ में बोली जाने वाली भाषा',
    'rv.title': 'नया हैंडऑफ़ — सेव करने से पहले जाँचें और संपादित करें', 'rv.ph': 'ट्रांसक्रिप्ट यहाँ दिखेगा…', 'rv.save': 'हैंडऑफ़ सेव करें', 'rv.discard': 'रद्द करें', 'rv.ai': 'AI सारांश बनाएँ',
    'rv.aiNote': 'AI द्वारा बनाया गया सारांश — सेव करने से पहले संपादित करें या हटाएँ। हर संख्या और दवा का नाम जाँचें।', 'rv.preview': 'संरचित SBAR पूर्वावलोकन यहाँ दिखेगा।',
    'cur.title': 'वर्तमान स्थिति', 'cur.vitals': 'नवीनतम वाइटल्स', 'cur.meds': 'उल्लिखित दवाएँ', 'ask.title': 'इस मरीज़ के बारे में पूछें',
    'ask.ph': 'जैसे: मरीज़ को किस चीज़ से एलर्जी है? रात के लिए क्या योजना है?', 'ask.btn': 'पूछें', 'ask.search': 'खोज रहे हैं…', 'ask.from': 'हैंडऑफ़ से {s}',
    'tl.title': 'मरीज़ की टाइमलाइन', 'hist.title': 'हैंडऑफ़ इतिहास', 'hist.none': 'अभी तक कोई सेव किया हुआ हैंडऑफ़ नहीं।', 'audio.unavail': 'ऑडियो लोड नहीं हो सका।', 'hist.by': '{name} द्वारा', 'hist.orig': 'मूल ट्रांसक्रिप्ट',
    'ai.summary': 'AI सारांश', 'ai.reviewed': '{m}, नर्स द्वारा जाँचा गया',
    'risk.score': 'जोखिम स्कोर', 'risk.note': 'नियम-आधारित प्रारंभिक चेतावनी स्कोर, चिकित्सकीय रूप से सत्यापित नहीं।', 'risk.none': 'अभी तक कोई जोखिम आकलन नहीं — हैंडऑफ़ रिकॉर्ड करें।',
    'vit.hr': 'हृदय गति', 'vit.rr': 'श्वसन दर', 'vit.spo2s': 'SpO₂', 'vit.temp': 'तापमान', 'vit.bp': 'बीपी', 'vit.none': 'अभी तक कोई वाइटल्स दर्ज नहीं।', 'meds.none': 'अभी तक कोई दवा उल्लिखित नहीं।', 'tl.none': 'अभी तक कोई घटना नहीं।',
    'sbar.situation': 'स्थिति (S)', 'sbar.background': 'पृष्ठभूमि (B)', 'sbar.assessment': 'आकलन (A)', 'sbar.recommendation': 'सिफ़ारिश (R)', 'sbar.none': 'इस हैंडऑफ़ में नहीं बताया गया।',
    'sbar.complete': 'हैंडऑफ़ की पूर्णता: {n}%', 'sbar.missing': 'छूटा हुआ: {m}', 'sbar.novitals': 'कोई वाइटल संकेत नहीं मिले - ट्रांसक्रिप्ट में संख्याएँ जाँचें',
    'sbar.notdet': 'नहीं मिला: {list} - अगर ये बोले गए थे तो ट्रांसक्रिप्ट जाँचें', 'sbar.allergy': 'एलर्जी: {a}',
    'lvl.high': 'उच्च जोखिम', 'lvl.medium': 'निगरानी', 'lvl.low': 'स्थिर', 'lvl.unknown': 'आकलन नहीं हुआ', 'lvl.none': 'हैंडऑफ़ लंबित',
    'st.recording': 'रिकॉर्डिंग जारी है… हैंडऑफ़ बोलिए, फिर रोकें दबाइए।', 'st.mic': 'माइक्रोफ़ोन की अनुमति नहीं मिली या उपलब्ध नहीं है। "इसके बजाय टाइप करें" इस्तेमाल करें, या यह पेज localhost/HTTPS से खोलें।',
    'st.transcribing': 'ट्रांसक्राइब हो रहा है…', 'st.transcribed': 'ट्रांसक्रिप्शन हो गया — जाँचें और संपादित करें, फिर सेव करें।', 'st.tfail': 'ट्रांसक्रिप्शन विफल: {e}', 'st.typehint': 'हैंडऑफ़ टाइप या पेस्ट करें, फिर सेव करें।',
    'st.saved': 'हैंडऑफ़ सेव हो गया।', 'st.savefail': 'सेव नहीं हो सका: {e}', 'st.aiwait': 'लोकल मॉडल से सारांश बनाया जा रहा है…', 'st.aidone': 'सारांश तैयार - सेव करने से पहले जाँचें।', 'st.aifail': 'AI सारांश उपलब्ध नहीं: {e}',
    'adm.title': 'असाइनमेंट', 'adm.sub': 'हर मरीज़ की देखभाल कौन-सा डॉक्टर और कौन-सी नर्सें करती हैं। नर्सें वार्ड को सौंपी जाती हैं और उन वार्ड के हर मरीज़ को देखती हैं; डॉक्टर केवल अपने मरीज़ देखता है।',
    'adm.patients': 'मरीज़', 'adm.nursesTitle': 'नर्सें और उनके वार्ड', 'adm.doctors': 'डॉक्टर', 'adm.patient': 'मरीज़', 'adm.wardbed': 'वार्ड / बेड', 'adm.doctor': 'डॉक्टर',
    'adm.nursesOn': 'इस वार्ड की नर्सें', 'adm.nurse': 'नर्स', 'adm.assigned': 'सौंपे गए वार्ड', 'adm.covered': 'देखे जाने वाले मरीज़', 'adm.save': 'सेव करें', 'adm.noNurse': 'कोई नर्स नियुक्त नहीं',
    'adm.none': 'कोई नहीं', 'adm.noPatients': 'कोई मरीज़ नहीं', 'adm.docUpd': 'डॉक्टर बदल दिया गया।', 'adm.wardUpd': 'वार्ड बदल दिया गया।', 'adm.nurseSaved': 'नर्स का असाइनमेंट सेव हो गया।',
    'lang.en': 'अंग्रेज़ी', 'lang.hi': 'हिन्दी', 'lang.pa': 'पंजाबी', 'lang.ta': 'तमिल', 'lang.te': 'तेलुगु', 'lang.bn': 'बंगाली',
    'ev.handoff': 'हैंडऑफ़', 'ev.vitals': 'वाइटल्स', 'ev.medication': 'दवा', 'ev.allergy': 'एलर्जी', 'ev.risk': 'जोखिम', 'ev.admission': 'भर्ती',
    'tl.handoffRec': '{name} द्वारा हैंडऑफ़ दर्ज किया गया (पूर्णता {n}%)', 'tl.vitalsRec': 'वाइटल्स दर्ज: {list}', 'tl.med': 'दवा:', 'tl.allergy': 'एलर्जी दर्ज: {a}',
    'tl.admitted': 'भर्ती: {d}', 'tl.riskChange': 'जोखिम स्तर {a} -> {b} (स्कोर {n})', 'tl.noDx': 'निदान दर्ज नहीं'
  }
};
// vital-sign names in both languages (used for chips, timeline text and risk reasons)
Object.assign(I18N.en, { 'vn.heart rate': 'heart rate', 'vn.respiratory rate': 'respiratory rate', 'vn.spo2': 'SpO2', 'vn.temperature': 'temperature', 'vn.blood pressure': 'blood pressure', 'vn.systolic bp': 'systolic BP', 'vn.blood sugar': 'blood sugar' });
Object.assign(I18N.hi, { 'vn.heart rate': 'हृदय गति', 'vn.respiratory rate': 'श्वसन दर', 'vn.spo2': 'SpO₂', 'vn.temperature': 'तापमान', 'vn.blood pressure': 'रक्तचाप', 'vn.systolic bp': 'सिस्टोलिक बीपी', 'vn.blood sugar': 'ब्लड शुगर' });
// whole sentences produced by the server
Object.assign(I18N.hi, {
  'srv:Supplemental oxygen in use: +2': 'अतिरिक्त ऑक्सीजन दी जा रही है: +2',
  'srv:Altered consciousness mentioned: +3': 'चेतना में बदलाव बताया गया: +3',
  'srv:Nurse reports deterioration: +2': 'नर्स ने हालत बिगड़ने की सूचना दी: +2',
  'srv:Chest pain reported: +2': 'सीने में दर्द बताया गया: +2',
  'srv:Breathing difficulty reported: +2': 'साँस लेने में कठिनाई बताई गई: +2',
  'srv:Escalation requested: +2': 'तुरंत समीक्षा/सूचना का अनुरोध: +2',
  'srv:Bleeding reported: +2': 'रक्तस्राव बताया गया: +2',
  'srv:No abnormal findings detected in this handoff.': 'इस हैंडऑफ़ में कोई असामान्य निष्कर्ष नहीं मिला।',
  'srv:No vital signs were detected in this handoff, so risk was not assessed.': 'इस हैंडऑफ़ में कोई वाइटल संकेत नहीं मिले, इसलिए जोखिम का आकलन नहीं हुआ।',
  'srv:Risk not updated: no vital signs were detected in this handoff': 'जोखिम अपडेट नहीं हुआ: इस हैंडऑफ़ में कोई वाइटल संकेत नहीं मिले',
  'srv:Situation described': 'स्थिति बताई गई', 'srv:Clinical background given': 'चिकित्सकीय पृष्ठभूमि दी गई', 'srv:Assessment stated': 'आकलन बताया गया',
  'srv:Recommendation / plan given': 'सिफ़ारिश / योजना दी गई', 'srv:Vital signs mentioned': 'वाइटल संकेत बताए गए', 'srv:Medications mentioned': 'दवाएँ बताई गईं', 'srv:Allergy status stated': 'एलर्जी की स्थिति बताई गई',
  'srv:Incorrect email or password': 'ईमेल या पासवर्ड गलत है', 'srv:Not authenticated': 'लॉग इन नहीं है', 'srv:Invalid or expired token': 'सत्र अमान्य है या समाप्त हो गया है', 'srv:Session expired': 'सत्र समाप्त हो गया',
  'srv:No allergies are recorded for this patient.': 'इस मरीज़ की कोई एलर्जी दर्ज नहीं है।',
  'srv:I could not find anything about that in this patient\'s handoffs.': 'इस मरीज़ के हैंडऑफ़ में इसके बारे में कुछ नहीं मिला।',
  'srv:Patient not found': 'मरीज़ नहीं मिला', 'srv:Handoff not found': 'हैंडऑफ़ नहीं मिला', 'srv:Transcript is empty': 'ट्रांसक्रिप्ट खाली है', 'srv:The uploaded audio is empty': 'अपलोड की गई ऑडियो खाली है',
  'srv:Audio file is too large': 'ऑडियो फ़ाइल बहुत बड़ी है', 'srv:No audio for this handoff': 'इस हैंडऑफ़ की कोई ऑडियो नहीं है', 'srv:The language model is not enabled on this server': 'इस सर्वर पर भाषा मॉडल चालू नहीं है',
  'srv:A user with that email already exists': 'इस ईमेल का उपयोगकर्ता पहले से मौजूद है', 'srv:Nurse not found': 'नर्स नहीं मिली'
});
const _RISKWORD = { en: { high: 'HIGH', medium: 'MEDIUM', low: 'LOW', unknown: 'UNKNOWN', none: 'none' }, hi: { high: 'उच्च', medium: 'मध्यम', low: 'कम', unknown: 'अज्ञात', none: 'कोई नहीं' } };

const LANG = ['en', 'hi'].includes(localStorage.getItem('ns_lang')) ? localStorage.getItem('ns_lang') : 'en';
document.documentElement.lang = LANG;

function t(key, vars) {
  let s = (I18N[LANG] && I18N[LANG][key] != null) ? I18N[LANG][key] : (I18N.en[key] != null ? I18N.en[key] : key);
  if (vars) for (const k of Object.keys(vars)) s = s.split('{' + k + '}').join(vars[k]);
  return s;
}
function setLang(l) { localStorage.setItem('ns_lang', l); location.reload(); }
function vitalName(raw) { const k = String(raw).toLowerCase().replace(/_/g, ' '); return I18N[LANG]['vn.' + k] || I18N.en['vn.' + k] || String(raw).replace(/_/g, ' '); }
function riskWord(w) { return (_RISKWORD[LANG][String(w).toLowerCase()]) || w; }

/* Translate text produced by the server. Unknown text is returned unchanged. */
function tSrv(s) {
  if (LANG === 'en' || !s) return s;
  const exact = I18N[LANG]['srv:' + s]; if (exact) return exact;
  let m;
  if ((m = s.match(/^(Respiratory rate|SpO2|Systolic BP|Heart rate|Temperature) (.+): \+(\d+)$/))) return vitalName(m[1]) + ' ' + m[2] + ': +' + m[3];
  if ((m = s.match(/^Handoff recorded by (.+) \(completeness (\d+)%\)$/))) return t('tl.handoffRec', { name: m[1], n: m[2] });
  if ((m = s.match(/^Vitals recorded: (.+)$/))) return t('tl.vitalsRec', { list: m[1].split(', ').map((x) => { const mm = x.match(/^(heart rate|respiratory rate|spo2|temperature|blood pressure|systolic bp|blood sugar) (.*)$/i); return mm ? vitalName(mm[1]) + ' ' + mm[2] : x; }).join(', ') });
  if ((m = s.match(/^Medication: (.+)$/))) return t('tl.med') + ' ' + m[1];
  if ((m = s.match(/^Allergy noted: (.+)$/))) return t('tl.allergy', { a: m[1] });
  if ((m = s.match(/^Admitted: (.+)$/))) return t('tl.admitted', { d: m[1] === 'no diagnosis recorded' ? t('tl.noDx') : m[1] });
  if ((m = s.match(/^Risk level (\w+) -> (\w+) \(score (\d+)\)$/))) return t('tl.riskChange', { a: riskWord(m[1]), b: riskWord(m[2]), n: m[3] });
  if ((m = s.match(/^Allergies: (.+)$/))) return 'एलर्जी: ' + m[1];
  if ((m = s.match(/^Medications mentioned in handoffs: (.+)$/))) return 'हैंडऑफ़ में बताई गई दवाएँ: ' + m[1];
  if ((m = s.match(/^Requires role: (.+)$/))) return 'इस काम के लिए भूमिका चाहिए: ' + m[1];
  if ((m = s.match(/^Unknown (?:ward|doctor): (.+)$/))) return 'अज्ञात: ' + m[1];
  if ((m = s.match(/^Transcription failed: (.+)$/))) return 'ट्रांसक्रिप्शन विफल: ' + m[1];
  return s;
}

/* Fill static markup: data-i18n (text), data-i18n-ph (placeholder), data-i18n-title on <title>. */
function applyI18n() {
  document.querySelectorAll('[data-i18n]').forEach((el) => { el.textContent = t(el.dataset.i18n); });
  document.querySelectorAll('[data-i18n-ph]').forEach((el) => { el.placeholder = t(el.dataset.i18nPh); });
  const tt = document.querySelector('title[data-i18n-title]'); if (tt) document.title = 'NurseSync AI — ' + t(tt.dataset.i18nTitle);
}
function langPicker(extra) {
  return `<select class="lang-pick" aria-label="${t('lang.label')}" onchange="setLang(this.value)" ${extra || ''}>
    <option value="en" ${LANG === 'en' ? 'selected' : ''}>English</option><option value="hi" ${LANG === 'hi' ? 'selected' : ''}>हिन्दी</option></select>`;
}

/* ---- Data display translation (names, wards, diagnoses, medicines) ----
   Display only: stored data stays as entered. Known terms are replaced from a
   glossary; anything not in the glossary is shown unchanged. */
const DATA_HI = {
  names: {
    'John Smith':'जॉन स्मिथ','Robert Johnson':'रॉबर्ट जॉनसन','David Miller':'डेविड मिलर','Emily Brown':'एमिली ब्राउन',
    'Priya Nair':'प्रिया नायर','Anjali Mehta':'अंजलि मेहता','Michael Lee':'माइकल ली','Aisha Khan':'आयशा खान',
    'Karan Singh':'करण सिंह','Ramesh Chandra':'रमेश चंद्र','Sunita Verma':'सुनीता वर्मा','Mohan Lal':'मोहन लाल',
    'Sarah R.':'सारा आर.','Meera Iyer':'मीरा अय्यर','Daniel Okafor':'डेनियल ओकाफोर','Kavita Singh':'कविता सिंह',
    'Dr. Williams':'डॉ. विलियम्स','Dr. Patel':'डॉ. पटेल','Dr. Chen':'डॉ. चेन','Dr. Sharma':'डॉ. शर्मा','Admin':'एडमिन'
  },
  terms: {
    'Ward':'वार्ड','ICU':'आईसीयू',
    'Post-op recovery':'ऑपरेशन के बाद रिकवरी','appendectomy':'अपेंडिक्स की सर्जरी','Post-op cholecystectomy':'पित्ताशय सर्जरी के बाद',
    'Pneumonia':'निमोनिया','COPD exacerbation':'सीओपीडी का बढ़ना','Sepsis':'सेप्सिस','under observation':'निगरानी में',
    'Diabetic ketoacidosis':'डायबिटिक कीटोएसिडोसिस','Acute asthma':'तीव्र अस्थमा','Chest pain':'सीने में दर्द','observation':'निगरानी',
    'Urinary tract infection':'मूत्र मार्ग संक्रमण','Femur fracture':'जांघ की हड्डी का फ्रैक्चर','post-op':'ऑपरेशन के बाद',
    'Heart failure':'हृदय गति रुकना','Diabetes with foot infection':'मधुमेह के साथ पैर का संक्रमण','Diabetes':'मधुमेह',
    'Hypertension':'उच्च रक्तचाप','Fever':'बुखार','Anaemia':'एनीमिया','Anemia':'एनीमिया',
    'Paracetamol':'पैरासिटामोल','Insulin':'इंसुलिन','Metformin':'मेटफॉर्मिन','Aspirin':'एस्पिरिन','Amoxicillin':'एमोक्सिसिलिन',
    'Ceftriaxone':'सेफ्ट्रियाक्सोन','Furosemide':'फ्यूरोसेमाइड','Salbutamol':'सैल्बुटामोल','Morphine':'मॉर्फिन','Penicillin':'पेनिसिलिन'
  }
};
const _hiKeys = Object.keys(DATA_HI.names).concat(Object.keys(DATA_HI.terms)).sort((a, b) => b.length - a.length);
const _hiMap = Object.assign({}, DATA_HI.terms, DATA_HI.names);
const _hiRe = new RegExp('(?<![A-Za-z])(' + _hiKeys.map((k) => k.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('|') + ')(?![A-Za-z])', 'gi');
const _hiLower = {}; Object.keys(_hiMap).forEach((k) => { _hiLower[k.toLowerCase()] = _hiMap[k]; });
function tData(s) {
  if (LANG !== 'hi' || s == null) return s;
  return String(s).replace(_hiRe, (m) => _hiLower[m.toLowerCase()] || m);
}
