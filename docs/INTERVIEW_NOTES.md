# Interview notes

## One-minute description

Agent PaperPal is a five-member team project that helps researchers prepare DOCX manuscripts for supported academic styles. The project combines an existing bounded CrewAI/Gemini workflow for unstructured interpretation with a newer FastAPI/PostgreSQL/Redis/Celery core that makes formatting runs durable and verifies the output file after it is generated.

## Defensible technical points

- The live frontend supports APA 7, IEEE, Vancouver, Springer, and Chicago and selects its API contract by capability detection, which prevents a hosted legacy service from breaking the UI during a backend migration.
- The v1 flow hashes the source and selected profile, records ordered lifecycle events, uses a worker for processing, and reopens the output DOCX for independent verification.
- The verification model distinguishes a score over measured checks from coverage of the entire ruleset, avoiding a misleading “fully compliant” claim.
- The AI component is bounded: fixed Parse, Transform, and Validate stages use tools within a controlled workflow. High-confidence formatting checks remain deterministic.

## Do not claim

- that v1 is already deployed as the public production backend
- that the project guarantees acceptance by a journal or full publisher compliance
- that citation conversion, plagiarism detection, claim verification, authentication, tenant isolation, or cloud object storage are complete v1 features
- an individual ownership claim that exceeds your documented work in the five-person team

## Useful follow-up answer

“The project started as an AI-assisted hackathon formatter. We then separated the AI-heavy legacy flow from a durable v1 core, because a generated document needs evidence, not just model output. The core stores an immutable profile snapshot, queues work, verifies the reopened DOCX, and reports coverage so the UI does not overstate what was checked.”
