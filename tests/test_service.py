import asyncio

from pricing_poc.models import EventType, MarketEvent
from pricing_poc.service import PricingService


def test_event_is_consumed_asynchronously():
    async def scenario():
        service = PricingService()
        await service.start()
        await service.publish(
            MarketEvent(
                event_type=EventType.DEMAND,
                sku="SKU-ASYNC",
                cost=50,
                current_price=65,
                inventory_units=80,
                demand_index=1.3,
            )
        )
        await service.queue.join()
        assert "SKU-ASYNC" in service.decisions
        await service.stop()

    asyncio.run(scenario())

