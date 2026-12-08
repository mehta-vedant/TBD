---
title: Verified DOCX Pilot Roadmap
tags:
  - agent-paperpal
  - roadmap
  - delivery
status: in-progress
---

# Verified DOCX Pilot Roadmap

## Delivery gates

1. **Foundation**: version-pinned, reproducible containers; durable run contracts; compatibility tests.
2. **Rule governance**: immutable approved profile snapshots with exact evidence and applicability.
3. **Bounded workflow**: typed source manifest, agent handoffs, and validated formatting operations.
4. **Verification**: preservation, artifact facts, coverage-aware score, and critical blockers.
5. **Pilot UX**: web run trace, evidence report, review queue, and artifact download.
6. **Release**: fixtures, CI, security checks, staging smoke test, and PR review.

## Pilot scope

- Input: one existing DOCX manuscript.
- Profiles: APA 7 benchmark and one approved PLOS ONE original-research profile.
- User: one local development owner.
- Client: web application.
- Discovery: reviewer-only profile onboarding; not automatic per-run discovery.

## Non-goals

- PDF-to-DOCX conversion.
- Public self-service accounts and billing.
- Journal portal submission.
- Unbounded browser, shell, filesystem, or MCP tools for agents.

> [!warning] Current blocker
> The existing dependency ranges are not reproducible. Pin the Python stack before relying on a full dependency install or CI baseline.
