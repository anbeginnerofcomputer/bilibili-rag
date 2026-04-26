from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Any, Protocol


@dataclass(frozen=True)
class ChatMessage:
    role: str
    content: str


@dataclass(frozen=True)
class GenerationResult:
    text: str
    metadata: dict[str, Any] = field(default_factory=dict)


class LLMClient(Protocol):
    async def generate(self, messages: Sequence[ChatMessage]) -> GenerationResult:
        """Generate a response from provider-specific chat messages."""

