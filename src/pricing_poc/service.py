import asyncio

from .engine import PricingEngine
from .models import MarketEvent, PricingDecision


class PricingService:
    """In-memory broker/consumer boundary that can later be replaced by Kafka."""

    def __init__(self, engine: PricingEngine | None = None) -> None:
        self.engine = engine or PricingEngine()
        self.queue: asyncio.Queue[MarketEvent] = asyncio.Queue()
        self.decisions: dict[str, PricingDecision] = {}
        self._worker: asyncio.Task | None = None

    async def start(self) -> None:
        if self._worker is None:
            self._worker = asyncio.create_task(self._consume())

    async def stop(self) -> None:
        if self._worker is not None:
            self._worker.cancel()
            try:
                await self._worker
            except asyncio.CancelledError:
                pass
            self._worker = None

    async def publish(self, event: MarketEvent) -> None:
        await self.queue.put(event)

    async def _consume(self) -> None:
        while True:
            event = await self.queue.get()
            try:
                self.decisions[event.sku] = self.engine.decide(event)
            finally:
                self.queue.task_done()

