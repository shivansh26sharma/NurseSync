SHELL := /bin/bash

VENV     := .venv
DEMO_DIR := code/speech-to-text-demo

.PHONY: setup run docs docserve docbuild app-setup app test

### ---------------------------------------------------
### Speech-to-text demo
### ---------------------------------------------------
setup:
	python3 -m venv $(VENV)
	$(VENV)/bin/pip install -r $(DEMO_DIR)/requirements.txt

run:
	cd $(DEMO_DIR) && ../../$(VENV)/bin/uvicorn server:app

### ---------------------------------------------------
### NurseSync AI application (FastAPI backend + web client)
### ---------------------------------------------------
app-setup:
	python3 -m venv $(VENV)
	$(VENV)/bin/pip install -r code/backend/requirements.txt

app:
	cd code/backend && ../../$(VENV)/bin/uvicorn app.main:app

test:
	cd code/backend && ../../$(VENV)/bin/python -m pytest -q

### ---------------------------------------------------
### Make Documentation
### ---------------------------------------------------
docs-setup:
	python3 -m venv $(VENV)
	$(VENV)/bin/pip install -r requirements-docs.txt

docserve:
	$(VENV)/bin/mkdocs serve --livereload

docbuild:
	$(VENV)/bin/mkdocs build --strict

docs: docserve
