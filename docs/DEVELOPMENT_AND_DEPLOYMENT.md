# Development and deployment

## Local prerequisites

- Docker Desktop configured for Linux containers
- Node.js and npm for the frontend
- A free host port `8000` for the API; Compose also publishes PostgreSQL on `5432` and Redis on `6379`

## Start the v1 demo

```powershell
docker compose up --build --wait
```

Services started by `docker-compose.yml`:

| Service | Responsibility |
| --- | --- |
| `postgres` | Durable profiles, runs, and events |
| `redis` | Celery broker and result backend |
| `migrate` | Runs Alembic migrations before the API/worker |
| `api` | `main_v1:app` on port 8000 |
| `worker` | Processes queued v1 runs |

Start the React UI in another terminal:

```powershell
cd frontend
npm ci
npm run dev
```

Use `frontend/.env.local` if the API is not `http://localhost:8000`:

```dotenv
VITE_BACKEND_URL=http://localhost:8000
```

## Checks

```powershell
cd frontend
npm run lint
npm run build
```

The Python test suite requires a Python environment with the core dependencies:

```powershell
cd backend
python -m pip install -r requirements-core.txt
python -m unittest discover -s tests
```

## Current public deployment

The Vercel frontend is configured to call the existing Render legacy service. The UI checks the backend OpenAPI document before selecting a route family, so an older hosted backend does not cause v1 profile requests to fail. This keeps live style selection working while v1 is demonstrated locally.

## What a production v1 deployment still needs

Do not deploy the development Compose arrangement as-is to public users. A production rollout needs:

1. Managed PostgreSQL, Redis-compatible broker, and separate API/worker services.
2. Alembic migrations executed exactly once per release.
3. Private object storage replacing the shared local Docker volume.
4. Authentication, authorization, tenant isolation, rate limits, audit policy, and malware-safe upload handling.
5. Secret management for database, broker, AI-provider, and storage credentials.
6. Observability for queue latency, worker failures, verification outcomes, and artifact retention/deletion.
7. Integration tests against the actual hosted API contract before switching the public frontend to v1-only mode.

The project has the local architectural seam for these changes; it does not pretend that those operational controls are already in place.
