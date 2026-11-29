![Thapar Institute logo](assets/tiet-logo.png){ .tiet-logo }

**UCS503: Software Engineering (Project)**  
**Thapar Institute of Engineering & Technology, Patiala**

# :hospital: NurseSync AI: Voice-Driven Nurse Shift Handoff System

<p class="hero-sub">Speak. Sync. Care. — On-Premise Speech Capture, SBAR Structuring & Explainable Risk Flagging</p>

<div class="badge-row" markdown>
![Prototype](https://img.shields.io/badge/Final_System-v1.0-success)
![Frontend](https://img.shields.io/badge/Frontend-HTML_%2F_CSS_%2F_JS-orange)
![Backend](https://img.shields.io/badge/Backend-FastAPI_%2F_Python-009688)
![ASR](https://img.shields.io/badge/ASR_Engine-faster--whisper-blue)
![Processing](https://img.shields.io/badge/Processing-100%25_On--Premise-critical)
</div>

[:material-file-pdf-box: Final report](https://github.com/shivansh26sharma/NurseSync/blob/main/project-report-final/NurseSync_Report_Final.pdf){ .md-button .md-button--primary }
[:fontawesome-brands-github: View on GitHub](https://github.com/shivansh26sharma/NurseSync){ .md-button }

---

## :busts_in_silhouette: Academic & Team Profile

| Role | Team Member | Roll Number | Department |
|---|---|---|---|
| **Documentation, Speech-to-Text Backend & Deployment** | Shivansh Sharma | `1024030732` | Computer Science & Engineering |
| **Requirements, System Modelling & Backend Integration** | Ishaan Bhalla | `1024030950` | Computer Science & Engineering |
| **UML Modelling & Speech-to-Text Frontend** | Pushp Batheja | `1024030941` | Computer Science & Engineering |

- **Academic Supervisor:** Dr. Jeelani Asif
- **Course Code:** UCS503P — Software Engineering Project (Academic Year 2026–27)

---

## :pushpin: Executive Overview

Shift handoff is the moment a patient is most likely to fall through the cracks. When one nurse hands a ward over to the next, the transfer happens verbally, under time pressure, at the end of a long shift. Nothing is written down until later, if at all — and communication failure during handoff is a recognised contributor to preventable in-hospital harm.

!!! abstract "The Documentation Paradox"

    Nurses are given two options, and both fail. **Free-text notes** typed after the shift are fast but rushed, inconsistent, and written from memory. **Structured digital forms** are thorough but too slow to complete mid-shift, so staff skip them entirely. The information that matters most is the information least likely to be recorded.

**NurseSync AI** removes the tradeoff by letting the nurse do the thing they already do — talk — and handling the structuring automatically:

1. **Speech Capture Layer:** Records the spoken handoff directly in the browser, in the nurse's own language.
2. **On-Premise Transcription Engine:** Converts audio to text using a locally-hosted speech recognition model, with no external API call.
3. **Structured Handoff Record:** Presents the transcript for nurse review and correction before it is committed against the correct patient.

---

## :sparkles: Key Platform Capabilities

<div class="grid cards" markdown>

-   :material-shield-lock: **Fully On-Premise Transcription**

    ---

    Audio is transcribed **on the server, never in the cloud**. Handoffs contain protected health information, so routing that audio to a third-party API would create a privacy exposure no hospital could accept. No API key, no per-request cost, and no data leaving the institution.

-   :material-translate: **Multilingual Handoff Capture**

    ---

    Supports **English, Hindi, Punjabi, Tamil, Telugu and Bengali** — among roughly 99 languages — with either explicit language selection or automatic detection. Nursing staff in an Indian ward do not all hand off in English, and the system does not require them to.

-   :material-wifi-off: **Offline-Capable Operation**

    ---

    Once the recognition model is cached locally, transcription continues to function **with no internet connectivity**. A ward with an unreliable network does not lose its handoff records.

-   :material-record-circle: **Live Capture State Feedback**

    ---

    Explicit `Recording…` and `Transcribing…` states keep the user informed at every stage, so a nurse is never left guessing whether the system registered their handoff.

-   :material-account-check: **Nurse-in-the-Loop Review**

    ---

    Every transcript is returned to an **editable field** for correction before it is saved. Automated recognition assists the clinician; it never silently overwrites the clinical record.

-   :material-database-check: **Persistent Clinical Data Model**

    ---

    A relational schema of **11 tables** — users, patients, handoffs, vitals, medications, timeline events, risk assessments, audio recordings, wards and an audit log — implemented with SQLAlchemy and Alembic migrations (SQLite, PostgreSQL supported). The ER diagram below shows the eight core entities; wards, nurse-to-ward assignment and the audit log were added later.

</div>

---

## :building_construction: System Architecture & Layered Decomposition

NurseSync AI separates audio capture, speech recognition, structuring and clinical persistence across four implemented layers:

<div class="grid cards" markdown>

-   :material-monitor-dashboard: **Presentation Layer (HTML / CSS / JavaScript)**

    ---

    - Patient context header: name, age, ward, attending doctor, diagnosis.
    - Microphone capture via the browser `MediaRecorder` API.
    - Language selector (English, Hindi and other Whisper languages).
    - Interface language switch (English / Hindi) for all pages; patient data and transcripts are not translated.
    - Live recording and transcription state indicators.
    - Editable transcript field with per-patient handoff history.

-   :material-api: **API & Orchestration Layer (FastAPI / Uvicorn)**

    ---

    - `POST /transcribe` accepts audio and returns a transcript with a live SBAR preview.
    - `POST /handoffs` saves the reviewed handoff with extracted entities and an explainable risk score.
    - Patient timeline, question answering over a patient's own records, and admin endpoints.
    - Explicit error handling surfaced as readable messages to the UI.

-   :material-waveform: **Speech Recognition Engine (faster-whisper)**

    ---

    - Local CPU inference with int8 quantisation — no GPU required.
    - Model loaded once and **cached in memory**, not reloaded per request.
    - Beam search decoding for improved transcript accuracy.
    - Multilingual recognition with language probability scoring.

-   :material-database-outline: **Data & Persistence Layer (SQLAlchemy / Alembic)**

    ---

    - 11-table relational schema with migrations; SQLite by default, PostgreSQL via `DATABASE_URL`.
    - Handoffs, vitals, medications, timeline events and risk assessments are persisted per patient.
    - JWT authentication with role-based access (admin, doctor, nurse) and ward scoping.
    - An audit log records logins, patient views, handoff creation and audio playback.

</div>

---

## :bar_chart: Engineering Targets & Current Verification Status

Everything below was measured by scripts in `code/backend/benchmarks/` and `code/backend/tests/`. Items not yet measured are labelled as such.

| Evaluation Metric | Result | Status | Scope |
|---|---|---|---|
| **Automated tests** | 71 passing | <span class="status-done">Measured</span> | Auth, RBAC, full handoff pipeline, uploads, error handling |
| **SBAR + extraction latency** | 0.50 ms mean | <span class="status-done">Measured</span> | In-memory SQLite, 4 CPU cores; excludes transcription |
| **Save-handoff API latency** | 3.73 ms mean | <span class="status-done">Measured</span> | Authenticated request incl. database writes |
| **Extraction F1, held-out set** | Vitals 95.5%, medications 75.0%, allergies 66.7% | <span class="status-active">Small synthetic set (8)</span> | Development set (24) scores 100% but was used for tuning |
| **Database** | 11 tables, Alembic migrations | <span class="status-done">Verified on SQLite</span> | PostgreSQL supported via `DATABASE_URL`, not tested |
| **Hindi/Hinglish extraction F1** | Held-out: vitals 96.6%, medications 85.7%, allergies 77.8% | <span class="status-active">Small synthetic set (10)</span> | Glossary-based; allergy figure is pre-fix (later rule change makes the set no longer clean); Hindi speech accuracy not measured; Punjabi unsupported |
| **Word Error Rate (WER)** | Not yet measured | <span class="status-planned">Pending</span> | Needs recorded handoffs; run `benchmarks/bench_stt.py` |
| **Clinical validation** | None | <span class="status-planned">Not done</span> | Risk score is a heuristic; English-only structuring |

!!! warning "Scope Disclaimer"

    This system is an academic project. It has not been clinically validated and is **not approved for use in patient care**.

---

## :rocket: Running the Final System

The application runs on your own machine; this site hosts the documentation only.

```bash
git clone https://github.com/shivansh26sharma/NurseSync.git
cd NurseSync/code/backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m app.seed --demo        # demo users, patients and handoffs
uvicorn app.main:app             # open http://127.0.0.1:8000
python -m pytest -q              # 71 tests
```

!!! tip "Setup notes"

    Microphone access needs `localhost` or HTTPS. The first transcription downloads the Whisper model, so allow 10–20 s. Seed users and passwords are listed in `code/backend/README.md`.

## :clipboard: Live Evaluation Demonstration Scenarios

=== ":stethoscope: Scenario 1: Standard English Handoff"

    - **Setup:** Select `English` from the language selector.
    - **Spoken Input:** *"Patient in bed four, vitals stable overnight, temperature 37.2, blood pressure 120 over 80. Continued on IV antibiotics, next dose due at 8 PM."*
    - **Expected Result:** Transcript returned with `detected_language: en` and high confidence, rendered in the editable review field.
    - **Demonstrates:** The core capture-transcribe-review loop.

=== ":globe_with_meridians: Scenario 2: Hindi Handoff"

    - **Setup:** Set the language selector to `Hindi`.
    - **Spoken Input:** A handoff delivered in Hindi.
    - **Expected Result:** The transcript is produced in Hindi and the handoff is structured with vitals, medications, allergy and an explainable risk score; the original Devanagari words are kept for display.
    - **Demonstrates:** Multilingual support relevant to a real Indian clinical setting, with the original wording preserved.

=== ":memo: Scenario 3: Nurse Review & Correction"

    - **Setup:** Record any handoff containing a clinical term or drug name.
    - **Action:** Correct any misrecognised term directly in the transcript field, then save.
    - **Expected Result:** The corrected text — not the raw model output — is committed to the handoff history.
    - **Demonstrates:** The human-in-the-loop safeguard; automated recognition never writes unreviewed text to the record.

=== ":warning: Scenario 4: Backend Failure Handling"

    - **Setup:** Stop the `uvicorn` server, then attempt a recording.
    - **Expected Result:** The interface surfaces a readable `Transcription failed` message rather than failing silently.
    - **Demonstrates:** Explicit error propagation from API to user interface.

---

## :triangular_ruler: Formal Software Engineering Deliverables

| Deliverable | Description | Access |
|---|---|---|
| **Project Proposal** | Problem formulation, objectives, methodology and expected outcomes, authored in LaTeX | [:material-file-pdf-box: View Proposal PDF](https://github.com/shivansh26sharma/NurseSync/blob/main/project-proposal/NurseSync_Proposal.pdf) &bull; [:material-file-code: LaTeX source](https://github.com/shivansh26sharma/NurseSync/blob/main/project-proposal/NurseSync_Proposal.tex) |
| **Project Proposal Deck** | Project pitch presentation | [:material-file-pdf-box: View Pitch Deck PDF](https://github.com/shivansh26sharma/NurseSync/blob/main/project-proposal/NurseSync_Proposal_Presentation.pdf) |
| **Mid-Semester Prototype Report** | LaTeX evaluation report covering the speech-to-text prototype | [:material-file-pdf-box: View Prototype Report PDF](https://github.com/shivansh26sharma/NurseSync/blob/main/project-report-prototype-stage/NurseSync_Report_Prototype.pdf) |
| **Mid-Semester Prototype Presentation** | Progress deck for the prototype-stage evaluation | [:material-file-pdf-box: View Prototype Deck PDF](https://github.com/shivansh26sharma/NurseSync/blob/main/project-report-prototype-stage/NurseSync_Prototype_Presentation.pdf) |
| **Final Report & Presentation** | LaTeX final report (36 pages, including the UML diagrams, Gantt chart and test cases) | [Report PDF](https://github.com/shivansh26sharma/NurseSync/blob/main/project-report-final/NurseSync_Report_Final.pdf) • [LaTeX source](https://github.com/shivansh26sharma/NurseSync/blob/main/project-report-final/NurseSync_Report_Final.tex) |
| **UML Class Diagram** | Structural model of the system's classes and associations | [:material-file-pdf-box: View Class Diagram PDF](https://github.com/shivansh26sharma/NurseSync/blob/main/docs/Diagrams/Class_Diagram_NurseSync/Class_Diagram_NurseSync.pdf) |
| **UML Sequence Diagram** | Record, transcribe and summarise interaction flow | [:material-file-pdf-box: View Sequence Diagram PDF](https://github.com/shivansh26sharma/NurseSync/blob/main/docs/Diagrams/SequenceDiagram_NurseSync/NurseSync_Sequence_Diagram.pdf) |
| **UML Collaboration Diagram** | Object links and numbered messages for the record, transcribe and summarise flow | [:material-file-pdf-box: View Collaboration PDF](https://github.com/shivansh26sharma/NurseSync/blob/main/docs/Diagrams/CollaborationDiagram_NurseSync/CollaborationDiagram_NurseSync.pdf) |
| **UML Deployment Diagram** | Final-system nodes, execution environments and artifacts: workstation, application server, database server and GitHub hosting | [:material-file-pdf-box: View Deployment PDF](https://github.com/shivansh26sharma/NurseSync/blob/main/docs/Diagrams/DeploymentDiagram_NurseSync/DeploymentDiagram_NurseSync.pdf) |
| **Entity-Relationship Diagram** | Relational model with keys, multi-valued and derived attributes, and cardinality | [:material-file-pdf-box: View ER Diagram PDF](https://github.com/shivansh26sharma/NurseSync/blob/main/docs/Diagrams/NurseSync_ER_Diagram/NurseSync_ER_Diagram.pdf) |
| **UML Activity Diagram** | End-to-end handoff workflow with decision points and alternative paths | [:material-file-pdf-box: View Activity PDF](https://github.com/shivansh26sharma/NurseSync/blob/main/docs/Diagrams/NurseSync_Activity_Diagram/NurseSync_Activity_Diagram.pdf) |
| **Data Flow Diagrams** | Level 0 context diagram and Level 1 / Level 2 process decomposition | [:material-file-pdf-box: View DFD PDF](https://github.com/shivansh26sharma/NurseSync/blob/main/docs/Diagrams/DFDDiagrams_NurseSync/NurseSync_DFD_diagram.pdf) |
| **UML Use Case Diagram** | Actor boundaries and use case dependency modelling | [:material-file-pdf-box: View Use Case PDF](https://github.com/shivansh26sharma/NurseSync/blob/main/docs/Diagrams/UseCaseDiagram_NurseSync/UseCaseDiagram_NurseSync.pdf) |
| **Master Gantt Chart & Schedule** | Project schedule with progress tracking | [:material-file-pdf-box: View Gantt PDF](https://github.com/shivansh26sharma/NurseSync/blob/main/docs/NurseSync_Gantt_Chart.pdf) |
| **Test Cases** | 12 system test cases executed against the running application | [:material-file-pdf-box: View Test Cases PDF](https://github.com/shivansh26sharma/NurseSync/blob/main/docs/NurseSync_Test_Cases.pdf) |
| **Weekly Progress Journals** | Per-member week-by-week contribution records | [:material-notebook: Read journals](journals/index.md) |

---

## :calendar: Project Roadmap & Development Phases

| Phase | Milestone / Engineering Objectives | Timeline | Status |
|---|---|---|---|
| **Phase 1: Inception** | Project ideation, clinical problem research, stack definition, repository and Git pipeline setup | Aug 03 – Aug 23, 2026 | <span class="status-done">Completed</span> |
| **Phase 2: Requirements & Modelling** | LaTeX project proposal, UML use case diagram, Level 0 & Level 1 DFDs, activity diagram | Aug 24 – Sep 06, 2026 | <span class="status-done">Completed</span> |
| **Phase 3: Prototype & Evaluation** | Working speech-to-text prototype, ER model, GitHub Pages deployment, evaluation deck | Sep 07 – Sep 20, 2026 | <span class="status-done">Completed</span> |
| **Phase 4: Persistence & Structuring** | PostgreSQL-backed handoff persistence, automated SBAR summarisation, patient timeline population | Sep 21 – Oct 25, 2026 | <span class="status-done">Completed</span> |
| **Phase 5: Final Delivery** | Risk-flagging model, authentication and role-based access, WER benchmarking, final report and defence deck | Oct 26 – Nov 25, 2026 | <span class="status-active">Delivered; WER benchmark pending</span> |

---

**NurseSync AI** • Voice-Driven Nurse Shift Handoff System • Academic Year 2026–27
*Thapar Institute of Engineering and Technology, Patiala*

---

## :triangular_ruler: Design Diagrams

All eight diagrams below are rendered from the PDFs in `docs/Diagrams/<Name>/`; click a PDF button for the full-resolution vector file.

### Use Case Diagram
![Use case diagram](assets/usecase.png)

[:material-file-pdf-box: PDF](https://github.com/shivansh26sharma/NurseSync/blob/main/docs/Diagrams/UseCaseDiagram_NurseSync/UseCaseDiagram_NurseSync.pdf){ .md-button }

### Class Diagram
![Class diagram](assets/class.png)

[:material-file-pdf-box: PDF](https://github.com/shivansh26sharma/NurseSync/blob/main/docs/Diagrams/Class_Diagram_NurseSync/Class_Diagram_NurseSync.pdf){ .md-button }

### Sequence Diagram - Record, Transcribe, Summarise
![Sequence diagram](assets/sequence.png)

[:material-file-pdf-box: PDF](https://github.com/shivansh26sharma/NurseSync/blob/main/docs/Diagrams/SequenceDiagram_NurseSync/NurseSync_Sequence_Diagram.pdf){ .md-button }

### Collaboration Diagram - Record, Transcribe, Summarise
![Collaboration diagram](assets/collaboration.png)

[:material-file-pdf-box: PDF](https://github.com/shivansh26sharma/NurseSync/blob/main/docs/Diagrams/CollaborationDiagram_NurseSync/CollaborationDiagram_NurseSync.pdf){ .md-button }

### Activity Diagram
![Activity diagram](assets/activity.png)

[:material-file-pdf-box: PDF](https://github.com/shivansh26sharma/NurseSync/blob/main/docs/Diagrams/NurseSync_Activity_Diagram/NurseSync_Activity_Diagram.pdf){ .md-button }

### Data Flow Diagrams

#### Level 0
![DFD level 0](assets/dfd0.png)

#### Level 1
![DFD level 1](assets/dfd1.png)

#### Level 2
![DFD level 2](assets/dfd2.png)

[:material-file-pdf-box: PDF (Levels 0, 1, 2)](https://github.com/shivansh26sharma/NurseSync/blob/main/docs/Diagrams/DFDDiagrams_NurseSync/NurseSync_DFD_diagram.pdf){ .md-button }

### Deployment Diagram
![Deployment diagram](assets/deployment.png)

[:material-file-pdf-box: PDF](https://github.com/shivansh26sharma/NurseSync/blob/main/docs/Diagrams/DeploymentDiagram_NurseSync/DeploymentDiagram_NurseSync.pdf){ .md-button }

### Entity-Relationship Diagram
![ER diagram](assets/er.png)

[:material-file-pdf-box: PDF](https://github.com/shivansh26sharma/NurseSync/blob/main/docs/Diagrams/NurseSync_ER_Diagram/NurseSync_ER_Diagram.pdf){ .md-button }

