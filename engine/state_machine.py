from enum import StrEnum


class ContentStatus(StrEnum):
    IDEA = "IDEA"
    RESEARCHED = "RESEARCHED"
    SCRIPTED = "SCRIPTED"
    PRODUCED = "PRODUCED"
    QA_PASSED = "QA_PASSED"
    AWAITING_APPROVAL = "AWAITING_APPROVAL"
    APPROVED = "APPROVED"
    REVISION_REQUESTED = "REVISION_REQUESTED"
    REJECTED = "REJECTED"
    SCHEDULED = "SCHEDULED"
    PUBLISHED = "PUBLISHED"
    ANALYSED = "ANALYSED"
    NEEDS_ATTENTION = "NEEDS_ATTENTION"


ALLOWED_TRANSITIONS: dict[ContentStatus, set[ContentStatus]] = {
    ContentStatus.IDEA: {ContentStatus.RESEARCHED, ContentStatus.NEEDS_ATTENTION},
    ContentStatus.RESEARCHED: {ContentStatus.SCRIPTED, ContentStatus.NEEDS_ATTENTION},
    ContentStatus.SCRIPTED: {ContentStatus.PRODUCED, ContentStatus.REVISION_REQUESTED, ContentStatus.NEEDS_ATTENTION},
    ContentStatus.PRODUCED: {ContentStatus.QA_PASSED, ContentStatus.NEEDS_ATTENTION},
    ContentStatus.QA_PASSED: {ContentStatus.AWAITING_APPROVAL, ContentStatus.REVISION_REQUESTED},
    ContentStatus.AWAITING_APPROVAL: {ContentStatus.APPROVED, ContentStatus.REVISION_REQUESTED, ContentStatus.REJECTED},
    ContentStatus.APPROVED: {ContentStatus.SCHEDULED, ContentStatus.REVISION_REQUESTED},
    ContentStatus.REVISION_REQUESTED: {ContentStatus.SCRIPTED, ContentStatus.PRODUCED, ContentStatus.NEEDS_ATTENTION},
    ContentStatus.REJECTED: set(),
    ContentStatus.SCHEDULED: {ContentStatus.PUBLISHED, ContentStatus.NEEDS_ATTENTION},
    ContentStatus.PUBLISHED: {ContentStatus.ANALYSED},
    ContentStatus.ANALYSED: set(),
    ContentStatus.NEEDS_ATTENTION: {ContentStatus.RESEARCHED, ContentStatus.SCRIPTED, ContentStatus.PRODUCED},
}


def transition(current: ContentStatus, target: ContentStatus, *, approved_version: int | None = None,
               current_version: int | None = None) -> ContentStatus:
    """Validate a workflow transition, enforcing version-specific founder approval."""
    if target not in ALLOWED_TRANSITIONS[current]:
        raise ValueError(f"Invalid transition: {current.value} -> {target.value}")
    if target == ContentStatus.SCHEDULED:
        if approved_version is None or current_version is None or approved_version != current_version:
            raise ValueError("Scheduling requires approval for the exact current content version")
    return target
