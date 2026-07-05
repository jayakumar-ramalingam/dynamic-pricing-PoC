from datetime import datetime, timezone
from enum import StrEnum
from uuid import UUID, uuid4

from pydantic import BaseModel, Field, model_validator


class EventType(StrEnum):
    SALE = "sale"
    INVENTORY = "inventory"
    COMPETITOR_PRICE = "competitor_price"
    DEMAND = "demand"


class MarketEvent(BaseModel):
    event_id: UUID = Field(default_factory=uuid4)
    occurred_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    event_type: EventType
    sku: str = Field(min_length=1)
    cost: float = Field(gt=0)
    current_price: float = Field(gt=0)
    competitor_price: float | None = Field(default=None, gt=0)
    inventory_units: int = Field(ge=0)
    target_inventory_units: int = Field(default=100, gt=0)
    demand_index: float = Field(default=1.0, ge=0, le=3)

    @model_validator(mode="after")
    def current_price_must_cover_cost(self):
        if self.current_price < self.cost:
            raise ValueError("current_price must not be below cost")
        return self


class PricingDecision(BaseModel):
    event_id: UUID
    sku: str
    previous_price: float
    proposed_price: float
    published_price: float
    margin: float
    floor_price: float
    guardrail_applied: bool
    context_score: float
    reasons: list[str]
    processing_ms: float

