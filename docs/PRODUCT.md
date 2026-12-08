# Product scope and feature status

## Product definition

Agent PaperPal is a **journal-aware manuscript-preparation and evidence-review tool**. It helps an author select a supported style, produce a formatted Word document, and see which output checks passed, failed, or were not yet measurable.

It is not a publisher submission portal, a plagiarism detector, an automatic peer reviewer, or a system that can certify that a paper is ready for publication.

## Supported styles

The approved built-in profile set contains five styles:

| Profile | v1 profile key | v1 rule-set ID |
| --- | --- | --- |
| APA 7th Edition | `apa7` | `apa7-v1` |
| IEEE | `ieee` | `ieee-v1` |
| Vancouver | `vancouver` | `vancouver-v1` |
| Springer | `springer` | `springer-v1` |
| Chicago 17th Edition | `chicago` | `chicago17-v1` |

Each v1 profile is seeded with a source URL and SHA-256 hash. A run stores the hash of the selected profile so later edits cannot change the rules that governed an earlier artifact.

## Capability matrix

| Capability | Current public legacy service | Local v1 platform core | Status |
| --- | --- | --- | --- |
| Five-style selection | Yes | Yes | Implemented |
| DOCX preparation | Yes, via legacy pipeline | Yes, deterministic document-level normalization | Implemented |
| AI-assisted Parse/Transform/Validate flow | Yes when Gemini/CrewAI configuration is available | No; deliberately separated | Implemented only in legacy path |
| Immutable run record and source hash | No durable v1 record | Yes | Implemented locally |
| PostgreSQL + Redis + Celery processing | No | Yes | Implemented locally |
| Reopen output and measure checks | Legacy post-format checks | Yes, evidence-backed checks and coverage | Implemented |
| Journal discovery, review, and approval | Available in legacy API | Not moved to v1 | Legacy feature; requires human review |
| Citation conversion/validation | Legacy pipeline may attempt it | No deterministic v1 guarantee | Do not treat as verified v1 output |
| Authentication, roles, tenant isolation | No | No | Not implemented |
| Cloud object storage and retention controls | No | Local shared Docker volume only | Not production-ready |
| Production v1 deployment | No | Local Compose reference | Requires infrastructure work |

## User journey

1. The author opens the React UI and selects a supported profile.
2. The UI detects whether it is connected to the durable v1 API or the deployed legacy API.
3. In v1 mode, the author uploads a DOCX and provides the fixed pilot context (`research`, `initial`). The service validates the DOCX package and size, hashes it, snapshots the approved profile, and creates a run.
4. A Celery worker formats supported document-level properties, writes an artifact, reopens it, and records measured evidence.
5. The author views the result and downloads the DOCX. The evidence makes any unmeasured profile requirements clear.

## Product principles

- **Review before trust:** discovered journal guidance should be reviewed before it becomes an active profile.
- **Evidence over assertions:** verify the generated artifact rather than trusting the formatter.
- **Immutable context:** record source and rule snapshot hashes for each v1 run.
- **Bounded automation:** retain AI for unstructured interpretation; rely on deterministic checks for measurable formatting facts.
- **Truthful UX:** a partial score remains partial, even if all measured checks pass.
