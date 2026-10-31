SHELL := /bin/bash

VENV     := .venv
DEMO_DIR := code/speech-to-text-demo

.PHONY: setup run docs docserve docbuild

### ---------------------------------------------------
### Speech-to-text demo
### ---------------------------------------------------
setup:
	python3 -m venv $(VENV)
	$(VENV)/bin/pip install -r $(DEMO_DIR)/requirements.txt

run:
	cd $(DEMO_DIR) && ../../$(VENV)/bin/uvicorn server:app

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
