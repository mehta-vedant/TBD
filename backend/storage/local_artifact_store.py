"""Filesystem artifact storage used only for local development and tests."""

import os
from pathlib import Path


class LocalArtifactStore:
    """Store immutable artifacts under a root without trusting client paths."""

    def __init__(self, root: str | Path):
        self._root = Path(root).resolve()
        self._root.mkdir(parents=True, exist_ok=True)

    def write_source(self, *, run_id: str, content: bytes) -> str:
        object_key = f"sources/{run_id}/source.docx"
        target = self._resolve_key(object_key)
        target.parent.mkdir(parents=True, exist_ok=True)
        temporary = target.with_suffix(".partial")
        temporary.write_bytes(content)
        os.replace(temporary, target)
        return object_key

    def write_formatted_document(self, *, run_id: str, content: bytes) -> str:
        """Atomically retain the worker-produced DOCX as a separate artifact."""
        object_key = f"outputs/{run_id}/formatted.docx"
        target = self._resolve_key(object_key)
        target.parent.mkdir(parents=True, exist_ok=True)
        temporary = target.with_suffix(".partial")
        temporary.write_bytes(content)
        os.replace(temporary, target)
        return object_key

    def read(self, object_key: str) -> bytes:
        return self._resolve_key(object_key).read_bytes()

    def delete(self, object_key: str) -> None:
        target = self._resolve_key(object_key)
        if target.exists():
            target.unlink()

    def _resolve_key(self, object_key: str) -> Path:
        target = (self._root / object_key).resolve()
        if self._root not in target.parents:
            raise ValueError("Artifact key escapes the configured storage root.")
        return target
