# Verification model

## What v1 changes and measures

The v1 pilot applies and verifies these document-level properties when they are present in an approved profile:

- body font
- body font size
- paragraph line spacing
- top, bottom, left, and right page margins

The worker saves the formatted DOCX, then `verify_docx` reopens the saved bytes and measures the artifact. It does not infer success from the formatter's input or from an LLM response.

## Interpreting the result

| Field | Meaning |
| --- | --- |
| `compliance_score` | Percentage of the checks that were actually measured and passed. |
| `verification_coverage` | Percentage of all leaf requirements in the chosen rule profile that the verifier measured. |
| `unmeasured_rule_paths` | Profile requirements that were not measured by this pilot. |
| `status=pass` | Every requirement in the profile was measured and every measured check passed. |
| `status=partial` | Every measured check passed, but at least one profile requirement was not measured. |
| `status=needs_review` | At least one measured check failed. |
| `status=unmeasured` | The profile did not contain a property this verifier could measure. |

Therefore, a score of `100` and a status of `partial` means “all checks performed passed,” not “the document fully complies with a journal.”

## Deliberate exclusions

The v1 pilot does not yet verify or safely transform:

- factual accuracy, novelty, plagiarism, or research quality
- citation/reference correctness or conversion
- figure/table placement and publisher template requirements
- semantic headings, abstract quality, author metadata, or required declarations
- guidelines obtained from the web without review
- submission-system requirements or legal/ethical policy compliance

The legacy AI path may generate or check some broader signals, but those are not the same as v1 evidence and must not be described as deterministic v1 guarantees.

## Extending safely

Add a rule only when the formatter can apply it without rewriting scientific meaning and the verifier can measure the produced artifact independently. Each new rule should have fixture documents covering pass, fail, and partial coverage outcomes. Promote it only after reviewing false-positive and false-negative behavior against real manuscript samples.
