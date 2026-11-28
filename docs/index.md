![Thapar Institute logo](assets/tiet-logo.png){ .tiet-logo }

**UCS503: Software Engineering (Project)**  
**Thapar Institute of Engineering & Technology, Patiala**

# :hospital: NurseSync AI: Voice-Driven Nurse Shift Handoff System

<p class="hero-sub">Speak. Sync. Care. — Offline Multilingual Speech Capture, Automated Transcription & Structured Clinical Handoff Records</p>

<div class="badge-row" markdown>
![Prototype](https://img.shields.io/badge/Prototype-v0.1_Active-success)
![Frontend](https://img.shields.io/badge/Frontend-HTML_%2F_CSS_%2F_JS-orange)
![Backend](https://img.shields.io/badge/Backend-FastAPI_%2F_Python-009688)
![ASR](https://img.shields.io/badge/ASR_Engine-faster--whisper-blue)
![Processing](https://img.shields.io/badge/Processing-100%25_On--Premise-critical)
</div>

[:material-microphone: Open the live demo page](https://shivansh26sharma.github.io/NurseSync/demo/patient.html){ .md-button .md-button--primary }
[:fontawesome-brands-github: View on GitHub](https://github.com/shivansh26sharma/NurseSync){ .md-button }

---

## :busts_in_silhouette: Academic & Team Profile

| Role | Team Member | Roll Number | Department |
|---|---|---|---|
| **Documentation, Speech-to-Text Backend & Deployment** | Shivansh Sharma | `1024030732` | Computer Science & Engineering |
| **Requirements, System Modelling & Backend Integration** | Ishaan Bhalla | `1024030950` | Computer Science & Engineering |
| **UML Modelling & Speech-to-Text Frontend** | Pushp Batheja | `1024030941` | Computer Science & Engineering |

- **Academic Supervisor & Lab Instructor:** _To be completed_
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

-   :material-database-check: **Designed Clinical Data Model**

    ---

    A normalised relational schema spanning **seven core entities** — User, Patient, Handoff, Vitals, Medication, TimelineEvent and RiskPrediction — fully modelled in the ER diagram and scheduled for implementation in the next phase.

</div>

---

## :building_construction: System Architecture & Layered Decomposition

NurseSync AI separates audio capture, speech recognition, and clinical persistence across three implemented layers and one designed layer:

<div class="grid cards" markdown>

-   :material-monitor-dashboard: **Presentation Layer (HTML / CSS / JavaScript)**

    ---

    - Patient context header: name, age, ward, attending doctor, diagnosis.
    - Microphone capture via the browser `MediaRecorder` API.
    - Language selector with auto-detect fallback.
    - Live recording and transcription state indicators.
    - Editable transcript field with per-patient handoff history.

-   :material-api: **API & Orchestration Layer (FastAPI / Uvicorn)**

    ---

    - `POST /transcribe` endpoint accepting multipart audio upload.
    - Optional ISO-639-1 language parameter passed to the engine.
    - Structured JSON response with transcript, detected language and confidence.
    - Explicit error handling surfaced as readable messages to the UI.

-   :material-waveform: **Speech Recognition Engine (faster-whisper)**

    ---

    - Local CPU inference with int8 quantisation — no GPU required.
    - Model loaded once and **cached in memory**, not reloaded per request.
    - Beam search decoding for improved transcript accuracy.
    - Multilingual recognition with language probability scoring.

-   :material-database-outline: **Data & Persistence Layer** _(designed, not yet implemented)_

    ---

    - Seven-entity relational schema with defined cardinality constraints.
    - Fully specified in the Entity-Relationship diagram.
    - Handoffs are currently held in browser storage on the demo page.
    - PostgreSQL-backed persistence is the Phase 4 milestone.

</div>

---

## :bar_chart: Engineering Targets & Current Verification Status

The prototype is verified functionally end to end. Quantitative accuracy benchmarking is scheduled for the next development phase, and the table below distinguishes what has been measured from what remains a target.

| Evaluation Metric | Target Specification | Prototype Status | Verification Scope |
|---|---|---|---|
| **End-to-End Pipeline** | Record → transcribe → display | <span class="status-done">Verified</span> | Confirmed `200 OK` across repeated multilingual runs |
| **Cold-Start Latency** | Model load on first request | <span class="status-done">~10–20 s</span> | One-time cost; cached for all subsequent requests |
| **Warm Transcription Latency** | ≤ 5 s for a typical handoff clip | <span class="status-active">Observed, not benchmarked</span> | Formal timing measurement pending |
| **Language Coverage** | ≥ 6 Indian + English | <span class="status-done">6 + auto-detect</span> | English, Hindi, Punjabi, Tamil, Telugu, Bengali |
| **Word Error Rate (WER)** | ≤ 15% on clinical speech | <span class="status-planned">Not yet measured</span> | Requires an annotated handoff test set |
| **Handoff Persistence** | PostgreSQL-backed | <span class="status-planned">Browser storage only</span> | Schema modelled; implementation is Phase 4 |
| **SBAR Auto-Summarisation** | Structured clinical format | <span class="status-planned">Designed only</span> | Specified in the proposal; not yet built |

!!! warning "Scope Disclaimer"

    This system is an academic prototype. It has not been clinically validated and is **not approved for use in patient care**.

---

## :rocket: Interactive Prototype Demonstration

### 1. Running the Application

```bash
# 1. Clone the repository
git clone https://github.com/shivansh26sharma/NurseSync.git
cd NurseSync/code/speech-to-text-demo

# 2. Create an environment and install dependencies
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 3. Launch the transcription server
uvicorn server:app
```

Wait for `Application startup complete`, then confirm the server is live at `http://127.0.0.1:8000`. Open `index.html` through a local web server and click **Record Handoff**.

!!! danger "The hosted demo page still needs the backend running locally"

    The page published at `/demo/` is static. Transcription happens on `http://127.0.0.1:8000`, which only exists on your own machine, so **the hosted page cannot transcribe on its own** — you must start `uvicorn` locally first. Some browsers additionally block an HTTPS page from calling `http://127.0.0.1` as mixed content. For a reliable demonstration, serve the page locally over HTTPS with [mkcert](https://github.com/FiloSottile/mkcert) rather than relying on the hosted copy.

!!! tip "Two setup details that will cost you an evening otherwise"

    **Do not use `--reload` unscoped.** It watches the entire virtualenv, restarting the server continuously and discarding the loaded recognition model each time. If you need it while editing: `uvicorn server:app --reload --reload-exclude '.venv/*'`.

    **Microphone access requires a secure context.** Browsers only expose `getUserMedia` over HTTPS or on `localhost`, so opening the page as a `file://` URL blocks recording outright.

### 2. Live Evaluation Demonstration Scenarios

=== ":stethoscope: Scenario 1: Standard English Handoff"

    - **Setup:** Select `English` from the language selector.
    - **Spoken Input:** *"Patient in bed four, vitals stable overnight, temperature 37.2, blood pressure 120 over 80. Continued on IV antibiotics, next dose due at 8 PM."*
    - **Expected Result:** Transcript returned with `detected_language: en` and high confidence, rendered in the editable review field.
    - **Demonstrates:** The core capture-transcribe-review loop.

=== ":globe_with_meridians: Scenario 2: Hindi Handoff with Auto-Detection"

    - **Setup:** Leave the selector on `Auto-detect language`.
    - **Spoken Input:** A handoff delivered in Hindi.
    - **Expected Result:** The engine identifies the language without being told, returning `detected_language: hi` alongside its probability score.
    - **Demonstrates:** Multilingual support relevant to a real Indian clinical setting, with no configuration burden on the nurse.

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
| **Project Proposal Deck** | Project pitch presentation | [:material-file-pdf-box: View Pitch Deck PDF](https://github.com/shivansh26sharma/NurseSync/blob/main/docs/NurseSync_Proposal_ppt.pdf) |
| **Mid-Semester Prototype Report** | LaTeX evaluation report covering the speech-to-text prototype | [:material-file-pdf-box: View Prototype Report PDF](https://github.com/shivansh26sharma/NurseSync/blob/main/project-report-prototype-stage/NurseSync_Report_Prototype.pdf) |
| **Mid-Semester Prototype Presentation** | Progress deck for the prototype-stage evaluation | [:material-file-pdf-box: View Prototype Deck PDF](https://github.com/shivansh26sharma/NurseSync/blob/main/project-report-prototype-stage/NurseSync_Prototype_Presentation.pdf) |
| **UML Class Diagram** | Structural model of the system's classes and associations | [:material-file-pdf-box: View Class Diagram PDF](https://github.com/shivansh26sharma/NurseSync/blob/main/docs/Diagrams/Class_Diagram_NurseSync/Class_Diagram_NurseSync.pdf) |
| **UML Sequence Diagram** | Record, transcribe and summarise interaction flow | [:material-file-pdf-box: View Sequence Diagram PDF](https://github.com/shivansh26sharma/NurseSync/blob/main/docs/Diagrams/SequenceDiagram_NurseSync/SequenceDiagram_NurseSync.pdf) |
| **UML Collaboration Diagram** | Object links and numbered messages for the record, transcribe and summarise flow | [:material-file-pdf-box: View Collaboration PDF](https://github.com/shivansh26sharma/NurseSync/blob/main/docs/Diagrams/CollaborationDiagram_NurseSync/CollaborationDiagram_NurseSync.pdf) |
| **UML Deployment Diagram** | Final-system nodes, execution environments and artifacts: workstation, application server, database server and GitHub hosting | [:material-file-pdf-box: View Deployment PDF](https://github.com/shivansh26sharma/NurseSync/blob/main/docs/Diagrams/DeploymentDiagram_NurseSync/DeploymentDiagram_NurseSync.pdf) |
| **Entity-Relationship Diagram** | Relational model with keys, multi-valued and derived attributes, and cardinality | [:material-file-pdf-box: View ER Diagram PDF](https://github.com/shivansh26sharma/NurseSync/blob/main/docs/Diagrams/NurseSync_ER_Diagram/NurseSync_ER_Diagram.pdf) |
| **UML Activity Diagram** | End-to-end handoff workflow with decision points and alternative paths | [:material-file-pdf-box: View Activity PDF](https://github.com/shivansh26sharma/NurseSync/blob/main/docs/Diagrams/NurseSync_Activity_Diagram/NurseSync_Activity_Diagram.pdf) |
| **Data Flow Diagrams** | Level 0 context diagram and Level 1 / Level 2 process decomposition | [:material-file-pdf-box: View DFD PDF](https://github.com/shivansh26sharma/NurseSync/blob/main/docs/Diagrams/DataFlowDiagram_NurseSync/DataFlowDiagram_NurseSync.pdf) |
| **UML Use Case Diagram** | Actor boundaries and use case dependency modelling | [:material-file-pdf-box: View Use Case PDF](https://github.com/shivansh26sharma/NurseSync/blob/main/docs/Diagrams/UseCaseDiagram_NurseSync/UseCaseDiagram_NurseSync.pdf) |
| **Master Gantt Chart & Schedule** | Project schedule with progress tracking | [:material-file-excel: View Excel Gantt](https://github.com/shivansh26sharma/NurseSync/blob/main/docs/NurseSync_Gantt_Chart.xlsx) &bull; [:material-file-pdf-box: View Gantt PDF](https://github.com/shivansh26sharma/NurseSync/blob/main/docs/NurseSync_Gantt_Chart.pdf) |
| **Weekly Progress Journals** | Per-member week-by-week contribution records | [:material-notebook: Read journals](journals/index.md) |

---

## :calendar: Project Roadmap & Development Phases

| Phase | Milestone / Engineering Objectives | Timeline | Status |
|---|---|---|---|
| **Phase 1: Inception** | Project ideation, clinical problem research, stack definition, repository and Git pipeline setup | Aug 03 – Aug 23, 2026 | <span class="status-done">Completed</span> |
| **Phase 2: Requirements & Modelling** | LaTeX project proposal, UML use case diagram, Level 0 & Level 1 DFDs, activity diagram | Aug 24 – Sep 06, 2026 | <span class="status-done">Completed</span> |
| **Phase 3: Prototype & Evaluation** | Working speech-to-text prototype, ER model, GitHub Pages deployment, evaluation deck | Sep 07 – Sep 20, 2026 | <span class="status-active">Active Milestone</span> |
| **Phase 4: Persistence & Structuring** | PostgreSQL-backed handoff persistence, automated SBAR summarisation, patient timeline population | Sep 21 – Oct 25, 2026 | <span class="status-active">Delivered (WER benchmark pending)</span> |
| **Phase 5: Final Delivery** | Risk-flagging model, authentication and role-based access, WER benchmarking, final report and defence deck | Oct 26 – Nov 25, 2026 | <span class="status-active">Delivered (WER benchmark pending)</span> |

---

**NurseSync AI** • Voice-Driven Nurse Shift Handoff System • Academic Year 2026–27
*Thapar Institute of Engineering and Technology, Patiala*
