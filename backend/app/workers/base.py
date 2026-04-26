from typing import Protocol


class Worker(Protocol):
    async def start(self) -> None:
        """Start the worker."""

    async def stop(self) -> None:
        """Stop the worker."""

