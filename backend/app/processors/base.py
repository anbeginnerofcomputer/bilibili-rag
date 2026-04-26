from collections.abc import Sequence
from typing import Protocol

from app.domain import ProcessedDocument, RawContent


class ContentProcessor(Protocol):
    async def process(self, content: RawContent) -> Sequence[ProcessedDocument]:
        """Convert raw platform content into normalized documents."""

