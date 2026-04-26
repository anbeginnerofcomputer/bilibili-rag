from typing import Protocol

from app.domain import ContentRef, RawContent


class ContentConnector(Protocol):
    platform: str

    async def fetch(self, ref: ContentRef) -> RawContent:
        """Fetch raw platform content for a content reference."""

