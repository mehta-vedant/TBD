# Architecture

## Runtime split

The repository contains two intentionally separate backends.

```mermaid
flowchart TB
  Browser[React / Vite browser app]
  Browser --> Capability[GET /openapi.json]
  Capability -->|has /v1/rule-profiles| Platform[main_v1.py platform API]
  Capability -->|otherwise| Existing[main.py legacy API]

  Platform --> Runs[api/v1/runs.py]
  Runs --> Repo[SQLAlchemy RunRepository]
  Repo --> DB[(PostgreSQL)]
  Runs --> Store[LocalArtifactStore]
  Runs --> Queue[Celery / Redis]
  Queue --> Worker[worker.py]
  Worker --> Formatter[deterministic_formatter.py]
  Formatter --> Store

  Existing --> Crew[crew.py CrewAI workflow]
  Crew --> Gemini[Gemini provider adapter]
  Existing --> LegacyTools[legacy document, rule, discovery, and scoring tools]
```

### Legacy path

`backend/main.py` is the existing API used by the current Render deployment. It exposes the upload, pre-score, format, status/result/download, journal, and discovery routes. `backend/crew.py` defines the existing bounded Parse, Transform, and Validate CrewAI sequence, which uses document extraction, rule loading, deterministic compliance tools, and a document writer.

This is agentic in a narrow, defensible sense: the model-driven stages interpret unstructured manuscript and guideline content and use tools inside a fixed sequence. It is not an autonomous general-purpose agent and should not be described as one.

### v1 platform core

`backend/main_v1.py` provides a clean durable workflow without importing the legacy pipeline. Its Compose stack is:

- **FastAPI API** accepts and exposes runs.
- **PostgreSQL** stores profiles, runs, and ordered stage events.
- **Redis + Celery** moves run processing out of the API process.
- **Worker** obtains the immutable rule profile, formats, reopens, verifies, and persists the result.
- **Local artifact volume** is shared by API and worker for development.

## Run state machine

```mermaid
stateDiagram-v2
  [*] --> created
  created --> queued: dispatch
  queued --> running: worker started
  running --> verified: artifact verified
  queued --> failed: worker error
  running --> failed: formatting or verification error
```

Each transition is recorded as an ordered `stage_event`. A run can only become `verified` through `complete_verification`, which stores the verification report, compliance score, coverage, and formatted artifact key.

## API contract selection

The frontend does not assume that a hosted backend has been upgraded. When the tool screen opens it reads `/openapi.json`:

- If it finds `/v1/rule-profiles`, it uses the v1 endpoint family.
- If that path is absent, it selects the legacy API and uses the existing upload/pre-score/format/status/result routes.

This protects the live UI from a v1/legacy API mismatch. It is a compatibility bridge, not evidence that the hosted Render service is already a v1 deployment.

## Rules and artifacts

The v1 seed process reads JSON profiles in `backend/rules/`, computes a SHA-256 digest, and upserts approved records. On run creation, the API validates that the requested profile key and rule-set ID form an approved pair and captures the profile hash on the run. Source bytes are validated as a DOCX package, limited to 10 MiB, hashed, and stored before the run is recorded.

The current development artifact store is local disk. A production deployment needs an object store with restricted access, encryption, retention/deletion policy, and a database record that refers to object keys rather than user-controlled paths.
