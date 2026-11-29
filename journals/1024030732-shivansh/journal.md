# Weekly Progress Journal — Shivansh Sharma (Roll No: 1024030732)

**Project Name:** NurseSync AI (Voice-Driven Nurse Shift Handoff System) **Role:** Documentation & Diagrams, Speech-to-Text Backend, & Deployment

---

## Week 1 (Aug 3 - Aug 9): Project Inception & Ideation

- Formed the team with Ishaan Bhalla and Pushp Batheja for the UCS503P Software Engineering project.
- Participated in the team's brainstorming sessions to finalise our project concept: **NurseSync AI**, a voice-driven nurse shift handoff system built around the tagline "Speak. Sync. Care."
- Researched the problem space — verbal nurse handovers are unstructured and rushed, making them a known source of clinical information loss — and confirmed it was a real problem worth solving.
- Reviewed candidate speech-to-text approaches to check that automatic transcription was feasible within our semester timeline and without a paid API.

## Week 2 (Aug 10 - Aug 16): Repository Restructuring & Project Structure

- Restructured the team's GitHub repository to match the course-required project structure, aligning our folder layout with the prescribed template.
- Organised the repository into its required top-level directories so that documentation, source code, journals, and the staged project reports each had a clearly defined home.
- Set up my local git environment and agreed commit conventions with the team.

## Week 3 (Aug 17 - Aug 23): Project Proposal Documentation

- Formatted and finalised the project proposal into its final Word document, taking the team's drafted content through to a submission-ready deliverable.
- Applied consistent document structure throughout — heading hierarchy, typography, spacing, and table formatting — so the proposal read as a single professional document rather than merged drafts.
- Proofread the combined document and reconciled inconsistencies before the team submitted it.

## Week 4 (Aug 24 - Aug 30): Documentation Site & GitHub Pages Deployment

- Set up GitHub Pages deployment for the project, configuring a GitHub Actions workflow to build and publish the site automatically.
- Configured the workflow to trigger on pushes to the main branch and deploy the built output to the hosting branch, so the published page stays current without any manual step.
- Debugged the initial workflow runs and verified the deployed page rendered correctly at its public URL.

## Week 5 (Aug 31 - Sep 6): Speech-to-Text Backend — `/transcribe` Endpoint

- Built the `/transcribe` endpoint on the FastAPI backend, the core AI feature of the project.
- Implemented audio upload handling to receive the recorded clip as multipart form data and persist it server-side for processing.
- Wired the endpoint to the transcription model, including an optional language parameter so the caller can either specify the spoken language or let the model auto-detect it.
- Formatted the response into a clean JSON payload returning the transcript along with the detected language and its confidence score, and added error handling so failures surface as readable messages in the UI rather than silent errors.
- Loaded the model once and cached it in memory rather than per request, since reloading it on every call made transcription unacceptably slow.

## Week 6 (Sep 7 - Sep 13): ER Diagram, Local HTTPS & Hosted Demo Page

- Designed the complete **Entity-Relationship (ER) diagram** for the system, covering all entities with their key, multi-valued, and derived attributes, along with relationship attributes and cardinality constraints.
- Refined the diagram layout across several review iterations to remove connector overlaps and correct the cardinality on the Handoff–Patient relationship to many-to-one, and produced it in an editable draw.io format so the team can adjust it directly when assembling the final report.
- Set up local HTTPS using **mkcert** for the hosted demo page, generating a locally-trusted certificate for development.
- This was necessary because browsers only expose microphone access through `getUserMedia` on a secure context — without HTTPS the recording feature is blocked outright, so the demo could not run over plain HTTP.
- Verified the full pipeline end to end over the secure origin: record audio in the browser, upload to the backend, transcribe, and return the transcript, confirming successful responses from the endpoint.
- Consolidated the proposal, ER diagram, and deployed demo in preparation for the prototype-stage evaluation.

---

# Final Phase (Weeks 7 - 18)

## Week 7 (Sep 14 - Sep 20): Prototype-Stage Evaluation & Documentation Site

- Completed the documentation site and weekly journals and kept the GitHub Pages workflow building cleanly.
- Took part in the prototype-stage evaluation, demonstrating the recording-to-transcript pipeline and the deployed page.
- Agreed with the team what the final system would add: persistence, authentication, SBAR structuring, risk flagging and a measured evaluation.

## Week 8 (Sep 21 - Sep 27): Final System - Database Models & Migrations

- Designed the relational schema for the final system and implemented it with SQLAlchemy 2.0: users, patients, handoffs, vitals, medications, timeline events, risk assessments and audio recordings.
- Added Alembic migrations so the schema can be recreated from scratch, and made SQLite the zero-setup default with PostgreSQL selectable through one environment variable.

## Week 9 (Sep 28 - Oct 4): Final System - Patient, Handoff & Timeline APIs

- Built the patient, handoff and timeline endpoints on FastAPI, including the pipeline that stores a reviewed transcript together with its structured SBAR, vitals and medications.
- Kept the original recording linked to each handoff and added validation so unsafe recording paths and empty transcripts are rejected.

## Week 10 (Oct 5 - Oct 11): Final System - APIs & Explainable Risk Scoring

- Finished the remaining endpoints (dashboard counts, handoff history, audio retrieval).
- Started the risk model: a NEWS2-style score from extracted vitals plus concern phrases, designed so every flag lists the reasons behind it.

## Week 11 (Oct 12 - Oct 18): Final System - Risk Scoring

- Completed the explainable risk score with LOW, MEDIUM and HIGH levels and threshold rules.
- Logged a timeline event only when a patient's risk level actually changes, so the timeline shows trends rather than repeats.

## Week 12 (Oct 19 - Oct 25): Integration with the Web Client

- Worked with Pushp and Ishaan to connect the web pages to the API and fixed integration bugs found during end-to-end runs.
- Checked that a saved handoff updates the patient record, the risk label and the dashboard.

## Week 13 (Oct 26 - Nov 1): Automated Testing

- Wrote the pytest suite for the API: authentication, role-based access, the handoff pipeline, validation, audio handling and risk behaviour.
- Ran the application against test inputs and fixed the defects the tests exposed.

## Week 14 (Nov 2 - Nov 8): Testing & Benchmarks

- Finished the unit and API tests and wrote the extraction benchmark, with a development set used while building and a separate held-out set used only for reporting.
- Started the latency and speech-to-text benchmark scripts and kept every figure tied to a script that regenerates it.

## Week 15 (Nov 9 - Nov 15): Optional Local Language-Model Summary

- Added an optional summary generated by a local model through Ollama, kept separate from the rule-based SBAR so the rule-based result is never replaced.
- Built a grounding check that warns when a summary contains a number that is not in the transcript, and stored the nurse-edited summary apart from the draft.

## Week 16 (Nov 16 - Nov 22): Hindi & Hinglish Support

- Added a glossary-based normaliser so Hindi and Hinglish handoffs pass through the same SBAR, extraction and risk logic while the original words are kept for display.
- Tested it with real Whisper transcripts, which showed spelling variation, and added recovery rules for the common misspellings.

## Week 17 (Nov 23 - Nov 29): Final Report, Deck, Deliverables & Checks

- Wrote the final LaTeX report and the final presentation, and collected the UML diagrams, Gantt chart and test cases into one chapter.
- Restructured the repository and the docs folder to match the course template and checked the GitHub Pages build.
- Executed the system test cases against the running application and recorded the actual results.
- Added an audit log (admin-only page and API), fixed audio playback for recordings made on Safari and Chrome, and redesigned the English/Hindi interface switch and the login page.
- Rebuilt the final report with the final UML diagrams and corrected the GitHub Pages site to match the final system.
- Rehearsed the live demonstration and checked every deliverable against the evaluation notice.

## Week 18 (Nov 30): Final Evaluation & Live Demonstration

Final evaluation and live demonstration in Lab 105 at 8:00 AM.
