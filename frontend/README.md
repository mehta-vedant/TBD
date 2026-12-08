# Agent PaperPal frontend

React 19 and Vite power the polished single-page manuscript-preparation UI. Its primary entry point is `src/App.jsx`.

## API compatibility

The frontend supports both backend contracts in this repository:

- **v1 platform API:** it detects `/v1/rule-profiles`, lists immutable approved profiles, creates DOCX-only runs, and renders verification coverage/evidence.
- **Legacy API:** when the v1 route is absent, it retains the established journal search, upload, pre-score, formatting, polling, result, and download flow.

This is deliberate compatibility logic: the current public Render backend is legacy, while the local Docker demonstration is v1. Do not remove the fallback until the hosted service has been migrated and integration-tested.

## Supported profile labels

The UI presents APA 7th Edition, IEEE, Vancouver, Springer, and Chicago 17th Edition. The actual source of the list is the connected backend; profile availability should never be hard-coded as a claim of support.

## Local development

```powershell
npm ci
npm run dev
npm run lint
npm run build
```

The default API URL is `http://localhost:8000`. Set `VITE_BACKEND_URL` in `.env.local` for another API.

## Constraints

The UI is not proof of complete journal compliance. In v1 mode it must display the measured score together with coverage and unmeasured requirements. Features that depend on the legacy backend or an AI key are not v1 guarantees.

See the repository [documentation](../docs/PRODUCT.md) for the current feature matrix.
