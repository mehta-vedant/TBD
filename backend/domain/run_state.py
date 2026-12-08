"""State transitions for durable manuscript-preparation runs."""

from enum import StrEnum


class RunStatus(StrEnum):
    CREATED = "created"
    QUEUED = "queued"
    RUNNING = "running"
    AWAITING_REVIEW = "awaiting_review"
    VERIFIED = "verified"
    PUBLISHED = "published"
    FAILED = "failed"
    EXPIRED = "expired"


class InvalidRunTransition(ValueError):
    """Raised when a run attempts an unsafe lifecycle transition."""


_ALLOWED_TRANSITIONS = {
    RunStatus.CREATED: {RunStatus.QUEUED, RunStatus.FAILED, RunStatus.EXPIRED},
    RunStatus.QUEUED: {RunStatus.RUNNING, RunStatus.FAILED, RunStatus.EXPIRED},
    RunStatus.RUNNING: {
        RunStatus.AWAITING_REVIEW,
        RunStatus.VERIFIED,
        RunStatus.FAILED,
        RunStatus.EXPIRED,
    },
    RunStatus.AWAITING_REVIEW: {
        RunStatus.QUEUED,
        RunStatus.VERIFIED,
        RunStatus.FAILED,
        RunStatus.EXPIRED,
    },
    RunStatus.VERIFIED: {RunStatus.PUBLISHED, RunStatus.FAILED, RunStatus.EXPIRED},
    RunStatus.PUBLISHED: set(),
    RunStatus.FAILED: set(),
    RunStatus.EXPIRED: set(),
}


def transition(current: RunStatus, target: RunStatus) -> RunStatus:
    """Validate and return a permitted next status for a run."""
    if target not in _ALLOWED_TRANSITIONS[current]:
        raise InvalidRunTransition(
            f"Cannot transition a run from '{current}' to '{target}'."
        )
    return target
