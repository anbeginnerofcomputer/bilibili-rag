from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Any, Protocol


@dataclass(frozen=True)
class VectorDocument:
    id: str
    text: str
    embedding: Sequence[float]
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class VectorSearchResult:
    document: VectorDocument
    score: float


class VectorStore(Protocol):
    async def upsert(self, documents: Sequence[VectorDocument]) -> None:
        """Insert or update vector documents."""

    async def search(
        self,
        query_embedding: Sequence[float],
        limit: int = 5,
    ) -> Sequence[VectorSearchResult]:
        """Search similar documents by embedding."""

