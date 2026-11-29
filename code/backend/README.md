# NurseSync AI backend

FastAPI + SQLAlchemy application that turns a spoken nurse handoff into a structured, searchable clinical record.

## Run it

```bash
cd code/backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m app.seed --demo          # demo users, patients and two example handoffs
python -m app.seed --reset         # wipe all handoffs and recordings, reload a clean demo (12 patients, 4 doctors, 4 nurses)
uvicorn app.main:app               # http://127.0.0.1:8000
```

Open `http://127.0.0.1:8000` (the same process serves the frontend from `code/frontend`). `localhost` counts as a secure context, so the browser allows microphone access.

| Demo account | Password | Role |
|---|---|---|
| `sarah@hospital.org`, `meera@hospital.org`, `daniel@hospital.org`, `kavita@hospital.org` | `nurse123` | nurses (record handoffs for the patients on their assigned wards) |
| `williams@hospital.org`, `patel@hospital.org`, `chen@hospital.org`, `sharma@hospital.org` | `doctor123` | doctors (see only the patients assigned to them; add patients under their own name) |
| `admin@hospital.org` | `admin123` | admin (sees everyone; **Assignments** page shows and edits each patient's doctor and each nurse's wards; creates users) |

These are seed values for demonstration only. Change them, and set `SECRET_KEY`, before any real use.

## Configuration (environment variables)

| Variable | Default | Purpose |
|---|---|---|
| `DATABASE_URL` | `sqlite:///code/backend/nursesync.db` | Use `postgresql+psycopg://user:pass@host/db` for PostgreSQL |
| `SECRET_KEY` | dev placeholder | JWT signing key |
| `WHISPER_MODEL` | `base` | faster-whisper model size |
| `UPLOAD_DIR` | `code/backend/recordings` | Where audio clips are stored |
| `TOKEN_MINUTES` | `480` | Login session length |

## Database migrations

```bash
alembic upgrade head
```

Revisions 0001-0003 create all eleven tables: the eight ER entities, the `handoff_risk` link table for the many-to-many "Triggers" relationship, and `wards` with the `nurse_wards` link table that assigns nurses to wards.

## Tests and benchmarks

```bash
python -m pytest -q                         # 28 tests: SBAR, risk score, auth, RBAC, handoff pipeline
python benchmarks/bench_extraction.py       # entity-extraction accuracy (dev + held-out sets)
python benchmarks/bench_pipeline.py         # latency after transcription
python benchmarks/bench_stt.py              # WER + latency on YOUR recordings (see the file's docstring)
```

## API overview

| Method | Path | Role | Purpose |
|---|---|---|---|
| POST | `/api/auth/login` | public | Returns a JWT and the user |
| POST | `/api/auth/users` | admin | Create a user |
| GET | `/api/patients` | any | List / search patients with latest risk |
| POST | `/api/patients` | admin, doctor | Admit a patient |
| GET | `/api/patients/{id}` | any | Profile, risk, latest vitals, latest handoff |
| GET | `/api/patients/{id}/timeline` `/handoffs` `/vitals` `/medications` | any | Patient records |
| GET | `/api/patients/{id}/ask?q=` | any | Extractive Q&A over the patient's handoffs |
| POST | `/api/transcribe` | nurse, admin | Transcribe a clip and preview its SBAR (does not save) |
| POST | `/api/summarise` | any | SBAR preview for edited text |
| POST | `/api/patients/{id}/handoffs` | nurse, admin | Save a reviewed handoff: SBAR, entities, vitals, medications, risk, timeline |
| GET | `/api/handoffs/{id}` `/audio` | any | One handoff / its recording |
| GET | `/api/dashboard` | any | Ward counts and recent handoffs |

Interactive documentation is at `/docs` when the server is running.

## Not clinically validated

The risk score is a transparent early-warning heuristic modelled on the structure of NEWS2. SBAR structuring and entity extraction are rule-based. This is an academic prototype and must not be used to make care decisions.
