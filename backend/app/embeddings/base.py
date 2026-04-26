from collections.abc import Sequence
from typing import Protocol


class EmbeddingModel(Protocol):
    async def embed_texts(self, texts: Sequence[str]) -> Sequence[Sequence[float]]:
        """Embed a batch of texts with a provider-specific model."""

