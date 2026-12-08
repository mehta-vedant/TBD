"""Stable, content-addressed fingerprints for manuscript preparation runs."""

import hashlib
import json
from collections.abc import Mapping
from typing import Any


def canonical_json_sha256(value: Any) -> str:
    """Return a stable digest for JSON-compatible evidence or rule content."""
    canonical_payload = json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
    ).encode("utf-8")
    return hashlib.sha256(canonical_payload).hexdigest()


def create_run_fingerprint(
    *,
    source_bytes: bytes,
    rule_set_id: str,
    author_options: Mapping[str, Any],
    pipeline_version: str,
) -> str:
    """Hash every execution input that can change the produced artifact."""
    payload = {
        "author_options": author_options,
        "pipeline_version": pipeline_version,
        "rule_set_id": rule_set_id,
        "source_sha256": hashlib.sha256(source_bytes).hexdigest(),
    }
    return canonical_json_sha256(payload)
