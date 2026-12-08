# Agent PaperPal

Agent PaperPal is a manuscript-preparation project for researchers who need to adapt a DOCX manuscript to a supported academic style and review evidence about the resulting file. It combines an existing AI-assisted workflow with a newer durable, verification-first platform core.

It is a strong local demonstration and an evolving product foundation—not a claim that a document is fully compliant with every publisher requirement. The verifier reports what it actually measured and explicitly lists the rules it did not measure.

## What users can do today

- Choose one of five maintained built-in profiles: **APA 7th Edition, IEEE, Vancouver, Springer, or Chicago 17th Edition**.
- Upload a manuscript, run the legacy AI-assisted preparation flow, inspect its progress and download its generated artifact when the configured AI service is available.
- Run the local v1 workflow for a `.docx` manuscript: create an immutable run, keep an approved rule snapshot and source hash, process it with a Celery worker, and download the reopened, verified DOCX.
- Inspect a bounded reviewer queue, ordered lifecycle events, measured checks, coverage, and unmeasured rule paths through the v1 API.

## Two compatible execution paths

The repository deliberately preserves two paths while the project moves from a hackathon prototype to an auditable platform.

| Path | Where it runs | What it does | Important boundary |
| --- | --- | --- | --- |
| Legacy AI workflow | Current Render deployment | FastAPI routes drive the existing CrewAI/Gemini Parse, Transform, and Validate flow, journal discovery/review, scoring, formatting, and download. | Its job state and storage are legacy/in-process concerns; it is not the durable v1 system. |
| v1 platform core | Local Docker Compose stack | FastAPI, PostgreSQL, Redis, Celery, immutable approved profiles, artifact storage, deterministic formatting, and post-output verification. | The pilot safely normalizes document-level rules only; it does not rewrite manuscript text or prove complete journal compliance. |

The React frontend detects the API contract at runtime. It uses `/v1/rule-profiles` when a v1 service is available and otherwise falls back to the deployed legacy API, so the five-style selector remains usable on the public site.

## Architecture

```mermaid
flowchart LR
    UI[React + Vite frontend] --> Detect{API capability check}
    Detect -->|v1 available| V1[FastAPI v1]
    Detect -->|legacy API| Legacy[Legacy FastAPI + CrewAI]
    V1 --> PG[(PostgreSQL)]
    V1 --> Redis[(Redis)]
    Redis --> Worker[Celery worker]
    Worker --> Artifacts[Local artifact volume]
    Worker --> Verify[Reopen and verify DOCX]
    Legacy --> Gemini[Gemini through CrewAI]
    Legacy --> LegacyRules[Legacy rule and document tools]
```

Read the detailed documents before presenting or deploying the project:

- [Product scope and feature status](docs/PRODUCT.md)
- [Architecture and API contracts](docs/ARCHITECTURE.md)
- [Verification semantics and limitations](docs/VERIFICATION.md)
- [Local development and deployment guide](docs/DEVELOPMENT_AND_DEPLOYMENT.md)
- [Interview notes](docs/INTERVIEW_NOTES.md)

## Local demo: v1 platform core

Prerequisites: Docker Desktop using Linux containers and an available host port `8000` (plus `5432` and `6379` if you expose the included database and Redis ports).

```powershell
docker compose up --build --wait
```

Then open `http://localhost:8000/docs`, or start the frontend in a second terminal:

```powershell
cd frontend
npm ci
npm run dev
```

By default, the frontend calls `http://localhost:8000`. Set `VITE_BACKEND_URL` in `frontend/.env.local` to use another API. Stop the local demo without deleting its database using:

```powershell
docker compose down
```

`docker compose down -v` deletes local Docker volumes and is only appropriate when a clean reset is intentional.

## v1 API at a glance

| Endpoint | Purpose |
| --- | --- |
| `GET /health` | Health status for the v1 core. |
| `GET /v1/rule-profiles` | Lists approved built-in profiles and their rule hashes. |
| `POST /v1/runs` | Creates a DOCX-only run with a source hash and approved rule snapshot. |
| `GET /v1/runs` | Lists a bounded reviewer queue. |
| `GET /v1/runs/{run_id}` | Returns lifecycle events and verification evidence. |
| `GET /v1/runs/{run_id}/artifact` | Downloads the verified output once available. |

## Verification promise

The v1 formatter adjusts only the document-level fields it can safely observe: body font, font size, line spacing, and page margins. After saving, it reopens the DOCX and independently measures those facts. Its `compliance_score` is a score over measured checks only; `verification_coverage` is the portion of all profile requirements that were measured; and `unmeasured_rule_paths` makes the remaining gap visible.

That design means a 100 score with partial coverage is not presented as complete journal compliance. Citation conversion, factual claim checking, publisher-specific templates, and autonomous publishing decisions remain outside the v1 pilot.

## Development status

The current public frontend can use the existing legacy Render API. Deploying v1 as a public production service requires a managed PostgreSQL database, Redis-compatible broker, a separate worker process, migration execution, durable object storage, authentication/tenant boundaries, and production secrets. The repository supplies a local Compose reference implementation, not an accidental one-click production deployment.

## License and team context

This repository originated as a five-member hackathon project. Any presentation should describe work at the team level unless the individual contribution is known and can be stated precisely.
