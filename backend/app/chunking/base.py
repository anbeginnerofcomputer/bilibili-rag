from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Any, Protocol


@dataclass(frozen=True)
class TextChunk:
    id: str
    text: str
    metadata: dict[str, Any] = field(default_factory=dict)


class Chunker(Protocol):
    def split(
        self,
        document_id: str,
        text: str,
        metadata: dict[str, Any] | None = None,
    ) -> Sequence[TextChunk]:
        """Split normalized document text into retrievable chunks."""

