# Resume Rewrite Agent

A hybrid resume optimization system that combines **deterministic parsing**, **rule-based scoring**, and **controlled LLM editing** to produce polished `.docx` resumes.

## How It Works

```
Upload .docx → Parse → Score → Rewrite → Render → Download .docx
                                  ↑
                          Optional JD Match
```

| Layer | Purpose | Technology |
|-------|---------|------------|
| **Ingestion** | Extract structure from .docx | python-docx |
| **Understanding** | Classify sections, extract fields | Regex, spaCy |
| **Rule Engine** | Score with deterministic checks | 15 rules, 4 profiles |
| **Rewrite** | Controlled LLM bullet/summary improvement | OpenAI (or mock) |
| **Rendering** | Generate polished .docx from templates | docxtpl |
| **JD Matcher** | Compare resume against job descriptions | NLP + skill matching |

## Core Principles

- **Never fabricates** — no invented jobs, dates, degrees, or metrics
- **Fact validation** — every LLM output is checked against the original
- **Explainable** — every change includes before/after and justification
- **Deterministic first** — parsing and scoring work without any LLM

## Quick Start

### 1. Install

```bash
# Clone and enter the project
cd ResumeAI

# Create virtual environment
python -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -e ".[dev]"

# Download spaCy model
python -m spacy download en_core_web_sm
```

### 2. Configure

```bash
cp .env.example .env
# Edit .env and add your OpenAI API key (optional — mock client works without it)
```

### 3. Generate Templates

```bash
python scripts/seed_templates.py
```

### 4. Run the API

```bash
uvicorn app.main:app --reload --port 8000
```

### 5. Run the Frontend

```bash
streamlit run frontend/app.py --server.port 8501
```

### 6. Run Tests

```bash
pytest tests/ -v
```

## Optimisation Modes

| Mode | Focus |
|------|-------|
| **Clean Rewrite** | All rules — comprehensive improvement |
| **ATS Format** | Formatting, contact, skills — ATS compatibility |
| **Shorten One Page** | Length, verbosity — condense for early-career |
| **Stronger Bullets** | Bullet quality — action verbs, metrics, phrasing |

## Output Templates

| Template | Style |
|----------|-------|
| **ATS Friendly** | Minimal, standard fonts, no columns — optimised for ATS |
| **Modern Professional** | Clean typography, subtle colour accents — for direct submissions |

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/api/parse-resume` | Parse .docx → canonical JSON |
| `POST` | `/api/score-resume` | Score a parsed resume |
| `POST` | `/api/rewrite-resume` | Score + rewrite a parsed resume |
| `POST` | `/api/render-resume` | Render ResumeSchema → .docx |
| `POST` | `/api/full-pipeline` | Complete pipeline in one call |
| `POST` | `/api/analyze-job-description` | Match resume against JD |
| `GET`  | `/api/templates` | List available templates |
| `GET`  | `/health` | Health check |

## Project Structure

```
ResumeAI/
├── app/
│   ├── api/routes/          # FastAPI endpoints
│   ├── core/                # Config, dependencies
│   ├── models/              # Pydantic v2 schemas
│   ├── prompts/             # LLM prompt templates
│   ├── rules/               # Deterministic resume rules
│   ├── services/            # Business logic layers
│   ├── templates/           # .docx rendering templates
│   └── utils/               # Shared utilities
├── frontend/                # Streamlit MVP
├── tests/                   # pytest suite
├── scripts/                 # Template generation, CLI
└── outputs/                 # Rendered resumes
```

## Tech Stack

- **Python 3.11+**, FastAPI, Pydantic v2
- **python-docx** / **docxtpl** for .docx I/O
- **spaCy** for NLP
- **OpenAI** for controlled rewrites (optional)
- **Streamlit** for the frontend
- **pytest** for testing
- **ruff** + **mypy** for code quality

## License

MIT
