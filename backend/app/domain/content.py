from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class ContentRef:
    platform: str
    content_id: str
    content_type: str = "video"
    url: str | None = None


@dataclass(frozen=True)
class RawContent:
    ref: ContentRef
    title: str | None = None
    author: str | None = None
    text: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class ProcessedDocument:
    id: str
    source: ContentRef
    text: str
    metadata: dict[str, Any] = field(default_factory=dict)

