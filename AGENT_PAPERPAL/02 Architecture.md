---
title: Target Architecture
tags:
  - agent-paperpal
  - architecture
  - decision
status: approved
---

# Target Architecture

## Decisions

| Concern | Decision |
| --- | --- |
| Client | React/Vite web application first; Word add-in remains compatible during migration. |
| API | FastAPI REST with Server-Sent Events for run updates. |
| Durable state | PostgreSQL in hosted environments; SQLite only in isolated tests. |
| Background work | Linux Celery workers with Redis or Valkey as a private broker. |
| Artifacts | Storage adapter: local filesystem for development and S3-compatible storage when hosted. |
| Agents | Bounded CrewAI roles with typed, evidence-only internal tools. |
| Verification | DOCX package inspection plus isolated LibreOffice PDF rendering. |

## Workflow

```mermaid
flowchart LR
    A[Author inputs] --> B[Source manifest]
    B --> C[Approved rule snapshot]
    C --> D[Structure analyst]
    D --> E[Rule applicability analyst]
    E --> F[Formatting planner]
    F --> G[Deterministic DOCX renderer]
    G --> H[Artifact verifier]
    H --> I[Compliance critic]
    I --> J[Verified artifact or author review]
```

## Agent boundary

Agents retrieve anchored evidence, identify applicable approved rules, propose typed operations, and flag qualitative risks. Deterministic services own rule approval, file writes, score calculation, and publication decisions.

See [[05 Execution Roadmap]] for delivery order.
