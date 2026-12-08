# Agent PaperPal backend

The repository contains two backend applications with different responsibilities.

## Legacy AI workflow

`main.py` is the existing FastAPI application used by the current hosted service. Its `crew.py` implementation is a bounded CrewAI pipeline with **three** model-driven stages: Parse, Transform, and Validate. It also uses document extraction, format/rule tools, a document writer, post-format checks, and legacy journal discovery/review routes.

The workflow is agentic only in the bounded sense: language models interpret unstructured material through a fixed sequence and tool surface. It should not be presented as an autonomous research or submission agent.

Install its dependencies with `requirements.txt` and start it with:

```powershell
uvicorn main:app --reload
```

Its configured provider credentials and any external deployment settings are required for the AI path to work.

## v1 platform core

`main_v1.py` is the separate FastAPI platform API used by the recommended local Docker demo. It has no AI dependency in its processing path. It uses:

- `api/v1/runs.py` for DOCX-only intake and reviewer endpoints
- `persistence/` for SQLAlchemy models, rule profiles, run records, and ordered events
- `worker.py` for Celery processing
- `workflow/deterministic_formatter.py` for safe document-level normalization and post-output measurement
- `storage/` for development artifact storage

The v1 Compose stack starts PostgreSQL, Redis, a migration job, API, and worker:

```powershell
docker compose up --build --wait
```

Or install core dependencies and run the unit tests locally:

```powershell
python -m pip install -r requirements-core.txt
python -m unittest discover -s tests
```

## Verification boundary

v1 only formats and measures safe document-level properties such as body font, size, spacing, and margins. It persists a source hash and selected rule-profile hash, reopens the generated DOCX, and reports both measured-check score and total-profile coverage. It does not yet verify citations, scientific claims, templates, or submission readiness.

Read [the root documentation](../docs/ARCHITECTURE.md) before deploying or making an interview claim.
