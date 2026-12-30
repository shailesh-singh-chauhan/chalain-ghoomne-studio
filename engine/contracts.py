from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4


@dataclass
class TaskRecord:
    content_id: str
    agent: str
    task_type: str
    input_ref: str | None = None
    task_id: str = field(default_factory=lambda: str(uuid4()))
    status: str = "PENDING"
    retry_count: int = 0
    max_retries: int = 3
    output_ref: str | None = None
    error_message: str | None = None
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    updated_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class ContentRecord:
    title: str
    content_id: str = field(default_factory=lambda: str(uuid4()))
    status: str = "IDEA"
    version: int = 1
    approved_version: int | None = None
    language: str = "hi-IN-Hinglish"
    format: str = "reel_9x16"
    owner: str = "founder"
    source_refs: list[str] = field(default_factory=list)
    asset_refs: list[str] = field(default_factory=list)
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    updated_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
