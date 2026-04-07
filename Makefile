.PHONY: install dev ui test lint type-check format seed-templates

install:
	pip install -e ".[dev]"
	python -m spacy download en_core_web_sm

dev:
	uvicorn app.main:app --reload --port 8000

ui:
	streamlit run frontend/app.py --server.port 8501

test:
	pytest tests/ -v --cov=app --cov-report=term-missing

lint:
	ruff check app/ tests/ --fix

type-check:
	mypy app/

format:
	ruff format app/ tests/

seed-templates:
	python scripts/seed_templates.py
