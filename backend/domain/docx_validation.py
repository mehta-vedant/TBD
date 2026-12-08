"""Structural validation for DOCX upload bytes before they enter artifact storage."""

from io import BytesIO
from zipfile import BadZipFile, ZipFile

from docx import Document


class InvalidDocxError(ValueError):
    """The upload is not a safe, readable Office Open XML word-processing package."""


_REQUIRED_PARTS = {"[Content_Types].xml", "word/document.xml"}
_MAX_UNCOMPRESSED_BYTES = 50 * 1024 * 1024
_MAX_ARCHIVE_MEMBERS = 10_000


def validate_docx_bytes(content: bytes) -> None:
    """Reject malformed, encrypted, or implausibly expanded DOCX payloads."""
    try:
        with ZipFile(BytesIO(content)) as archive:
            members = archive.infolist()
            names = {member.filename for member in members}
            if not _REQUIRED_PARTS.issubset(names):
                raise InvalidDocxError("The upload is not a Word DOCX package.")
            if len(members) > _MAX_ARCHIVE_MEMBERS:
                raise InvalidDocxError("The DOCX contains too many archive members.")
            if sum(member.file_size for member in members) > _MAX_UNCOMPRESSED_BYTES:
                raise InvalidDocxError("The DOCX expands beyond the pilot safety limit.")
            if any(member.flag_bits & 0x1 for member in members):
                raise InvalidDocxError("Encrypted DOCX files are not supported.")
    except BadZipFile as exc:
        raise InvalidDocxError("The upload is not a valid ZIP-based DOCX package.") from exc

    try:
        Document(BytesIO(content))
    except Exception as exc:
        raise InvalidDocxError("The DOCX package could not be read safely.") from exc
