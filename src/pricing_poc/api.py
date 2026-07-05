from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, status

from .models import MarketEvent, PricingDecision
from .service import PricingService

service = PricingService()


@asynccontextmanager
async def lifespan(_: FastAPI):
    await service.start()
    yield
    await service.stop()


app = FastAPI(
    title="Margin-Preserving Pricing PoC",
    version="0.1.0",
    lifespan=lifespan,
)


@app.get("/health")
async def health() -> dict[str, str | int]:
    return {"status": "ok", "queued_events": service.queue.qsize()}


@app.post("/v1/events", status_code=status.HTTP_202_ACCEPTED)
async def ingest(event: MarketEvent) -> dict[str, str]:
    await service.publish(event)
    return {"event_id": str(event.event_id), "status": "accepted"}


@app.get("/v1/prices/{sku}", response_model=PricingDecision)
async def latest_price(sku: str) -> PricingDecision:
    decision = service.decisions.get(sku)
    if decision is None:
        raise HTTPException(status_code=404, detail="No pricing decision for SKU")
    return decision

