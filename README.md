# 🩺 NurseSync AI: Voice-Driven Nurse Shift Handoff System

### *Speak. Sync. Care.*

[![Frontend](https://img.shields.io/badge/Frontend-HTML%20%2F%20CSS%20%2F%20JavaScript-000000?style=flat-square&logo=html5&logoColor=white)](https://developer.mozilla.org/en-US/docs/Web/API/MediaRecorder)
[![Backend](https://img.shields.io/badge/Backend-FastAPI%20%2F%20Uvicorn-009688?style=flat-square&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Speech Engine](https://img.shields.io/badge/Speech%20Engine-faster--whisper%20%2F%20CPU%20int8-323330?style=flat-square&logo=openai&logoColor=white)](https://github.com/SYSTRAN/faster-whisper)
[![Docs](https://img.shields.io/badge/Docs-MkDocs%20Material-526CFE?style=flat-square&logo=materialformkdocs&logoColor=white)](https://shivansh26sharma.github.io/NurseSync/)
[![Institution](https://img.shields.io/badge/TIET-UCS503P%20Software%20Engineering-crimson?style=flat-square)](https://www.thapar.edu/)

---

## 📌 Overview

Shift handoff is the moment a patient is most likely to fall through the cracks. The transfer happens verbally, under time pressure, at the end of a long shift, and nothing is written down until later, if at all. Free-text notes are rushed and inconsistent; structured forms are thorough but too slow to complete mid-shift, so nurses skip them.

**NurseSync AI** removes that tradeoff. The nurse records the handoff in their own words and language; the audio is transcribed on the server and returned for review and correction before it is saved.

Transcription runs **locally on the server** using an offline speech model. This is a deliberate privacy decision: a handoff contains protected patient health information, and routing that audio to a third-party cloud API would create an exposure no hospital could accept. The model is multilingual (English, Hindi, Punjabi, Tamil, Telugu and Bengali among ~99 languages), which matters where nursing staff do not all hand off in English.

> **Status: complete.** Voice capture, on-premise transcription, SBAR structuring, vitals/medication/allergy extraction, explainable risk scoring, JWT authentication with nurse/doctor/admin roles, database persistence (SQLAlchemy + Alembic) and a web client are implemented in `code/backend` and `code/frontend`, with 71 automated tests (English and Hindi/Hinglish). Speech-to-text word error rate was **not measured** (no hand-transcribed recordings); extraction was evaluated on small synthetic sets; the risk score is a heuristic. Run with `cd code/backend && pip install -r requirements.txt && python -m app.seed --demo && uvicorn app.main:app`. Nothing here is approved for clinical use.

---

## ✨ Key Features (Implemented)

- **🎙️ In-Browser Voice Capture:** `MediaRecorder` records the handoff with live `Recording…` / `Transcribing…` state feedback.
- **📡 `/transcribe` API:** FastAPI endpoint accepting multipart audio with an optional language code; returns the transcript, detected language and confidence.
- **🧠 Offline faster-whisper Engine:** `base` model on CPU with int8 quantisation, loaded once and cached in memory.
- **🌐 Multilingual:** the nurse chooses the spoken language (English or Hindi are structured; other languages are transcribed only). The whole interface can also be switched between English and Hindi from the language picker (sidebar, or login page); patient data and transcripts stay as recorded.
- **✏️ Editable Review Step:** the nurse corrects the transcript before saving.
- **🗂️ Per-Patient Handoff History:** stored in browser `localStorage` in the demo.
- **🚨 Readable Error Handling:** backend failures surface as plain messages in the UI.

## 🧩 Design vs. Implementation

Everything that was specified in the design documents is implemented in the final system.

| Component | Specified in | Implemented in |
|---|---|---|
| PostgreSQL / SQL persistence (ER schema) | ER diagram | `app/models.py`, Alembic migrations |
| Medical entity extraction | Activity diagram, DFD Level 2 | `app/services/sbar.py`, `app/services/hindi.py` |
| Automatic SBAR summarisation | Activity diagram | `app/services/sbar.py` |
| Completeness scoring | Activity diagram | `app/services/sbar.py` |
| Deterioration risk classification | ER diagram (`RiskAssessment`) | `app/services/risk.py` |
| Authentication & role-based access | Proposal | `app/security.py`, `app/deps.py` |
| Audit log (added later) | n/a | `app/services/audit.py`, admin audit page |

---|---|
| PostgreSQL persistence (ER schema) | ER diagram |
| Medical entity extraction (NLP) | Activity diagram, DFD Level 2 |
| Automatic SBAR summarisation | Activity diagram |
| Completeness scoring | Activity diagram |
| Deterioration risk classification | ER diagram (`RiskAssessment`) |
| Authentication & role-based access | Proposal |

---

## 🏗️ System Architecture

```mermaid
flowchart TD
    subgraph Client["Frontend (HTML / CSS / JavaScript)"]
        UI["Record / Stop + language selector"]
        Review["Editable transcript review"]
        History["Per-patient history (localStorage)"]
    end

    subgraph API["Backend (FastAPI / Uvicorn)"]
        Endpoint["POST /transcribe"]
        Save["Save clip to recordings/ (UUID prefix)"]
    end

    subgraph STT["Speech Engine (faster-whisper)"]
        Model["base model, CPU, int8 (cached)"]
    end

    UI --> Endpoint --> Save --> Model
    Model --> Endpoint --> Review --> History
```

---

## 📂 Repository Structure

```
NurseSync/
├── .github/workflows/                      # GitHub Pages deployment (docs site + demo)
├── assets/                                 # Static assets and MkDocs style sources
│   └── stylesheets/extra.css
├── code/                                   # Application code (prototype)
│   └── speech-to-text-demo/
│       ├── server.py                       # FastAPI app exposing /transcribe
│       ├── requirements.txt
│       ├── patient.html                    # Speech-to-text demo page
│       ├── patients.html / dashboard.html / login.html
│       └── styles.css
├── docs/                                   # MkDocs documentation site source
│   ├── Diagrams/
│   │   ├── Class_Diagram_NurseSync/
│   │   ├── DFDDiagrams_NurseSync/          # Level 0, 1, 2
│   │   ├── NurseSync_ER_Diagram/
│   │   ├── NurseSync_Activity_Diagram/
│   │   ├── SequenceDiagram_NurseSync/
│   │   ├── CollaborationDiagram_NurseSync/
│   │   ├── DeploymentDiagram_NurseSync/
│   │   └── UseCaseDiagram_NurseSync/
│   ├── NurseSync_Gantt_Chart.pdf           # Project schedule
│   ├── NurseSync_Test_Cases.pdf            # System test cases
│   ├── assets -> ../assets                 # symlink
│   ├── journals -> ../journals             # symlink
│   └── index.md                            # Documentation homepage
├── journals/                               # Weekly progress journals
│   ├── 1024030732-shivansh/journal.md
│   ├── 1024030950-ishaan/journal.md
│   └── 1024030941-pushp/journal.md
├── project-proposal/                       # LaTeX proposal (PDF + source)
├── project-report-prototype-stage/         # Prototype report (PDF + LaTeX), presentation
├── project-report-final/                   # Final report (LaTeX + PDF) and presentation deck
├── mkdocs.yml                              # MkDocs Material configuration
├── requirements-docs.txt
├── Makefile
└── README.md
```

---

## 📐 Formal Software Engineering Deliverables

| Deliverable | Access |
|:---|:---|
| **Project Proposal** | [PDF](project-proposal/NurseSync_Proposal.pdf) • [LaTeX](project-proposal/NurseSync_Proposal.tex) |
| **Proposal Pitch Deck** | [PDF](project-proposal/NurseSync_Proposal_Presentation.pdf) |
| **Mid-Semester Prototype Report** | [PDF](project-report-prototype-stage/NurseSync_Report_Prototype.pdf) • [LaTeX](project-report-prototype-stage/NurseSync_Report_Prototype.tex) |
| **Mid-Semester Prototype Presentation** | [PDF](project-report-prototype-stage/NurseSync_Prototype_Presentation.pdf) |
| **UML Class Diagram** | [PDF](docs/Diagrams/Class_Diagram_NurseSync/Class_Diagram_NurseSync.pdf) |
| **UML Sequence Diagram** | [PDF](docs/Diagrams/SequenceDiagram_NurseSync/NurseSync_Sequence_Diagram.pdf) |
| **UML Collaboration Diagram** | [PDF](docs/Diagrams/CollaborationDiagram_NurseSync/CollaborationDiagram_NurseSync.pdf) |
| **UML Deployment Diagram** | [PDF](docs/Diagrams/DeploymentDiagram_NurseSync/DeploymentDiagram_NurseSync.pdf) |
| **Entity-Relationship Diagram** | [PDF](docs/Diagrams/NurseSync_ER_Diagram/NurseSync_ER_Diagram.pdf) |
| **UML Activity Diagram** | [PDF](docs/Diagrams/NurseSync_Activity_Diagram/NurseSync_Activity_Diagram.pdf) |
| **Data Flow Diagrams (L0–L2)** | [PDF](docs/Diagrams/DFDDiagrams_NurseSync/NurseSync_DFD_diagram.pdf) |
| **UML Use Case Diagram** | [PDF](docs/Diagrams/UseCaseDiagram_NurseSync/UseCaseDiagram_NurseSync.pdf) |
| **Master Gantt Chart** | [PDF](docs/NurseSync_Gantt_Chart.pdf) |
| **Test Cases** | [PDF](docs/NurseSync_Test_Cases.pdf) |

---

## 🚀 Getting Started

### 1. Prerequisites

- **Python** 3.10+
- A modern browser (Chrome, Edge, Safari) and a microphone

### 2. Run the Speech-to-Text Demo

```bash
cd code/speech-to-text-demo
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn server:app
```

Wait for `Application startup complete`; `http://127.0.0.1:8000` should return `{"status": "ok", ...}`.

Then open `patient.html` through a local web server (for example VS Code Live Server). **Microphone access requires a secure context**, so opening the file directly as `file://` blocks recording. For a hosted demo over HTTPS use [mkcert](https://github.com/FiloSottile/mkcert).

> The first transcription after a cold start takes ~10–20 s while the model loads; later requests are fast.

### 3. API

`POST /transcribe` — `multipart/form-data` with `audio` (file, required) and `language` (ISO-639-1, optional).

```json
{ "transcript": "...", "detected_language": "en", "language_probability": 0.994 }
```

### 4. Serve the Documentation Site (MkDocs)

```bash
make docs-setup
make docs
```

Site: `http://127.0.0.1:8000/` (published at https://shivansh26sharma.github.io/NurseSync/).

---

## 👥 Authors & Team Information

Developed as part of **UCS503P: Software Engineering Project** at **Thapar Institute of Engineering and Technology (TIET), Patiala**.

| Name | Roll Number | Department |
|:---|:---|:---|
| **Shivansh Sharma** | `1024030732` | Computer Science & Engineering |
| **Ishaan Bhalla** | `1024030950` | Computer Science & Engineering |
| **Pushp Batheja** | `1024030941` | Computer Science & Engineering |

---

**NurseSync AI** • Voice-Driven Nurse Shift Handoff • Academic Year 2026-27
