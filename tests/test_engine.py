from pricing_poc.engine import PricingEngine
from pricing_poc.models import EventType, MarketEvent


def event(**updates):
    values = dict(
        event_type=EventType.COMPETITOR_PRICE,
        sku="SKU-001",
        cost=80,
        current_price=91,
        competitor_price=82,
        inventory_units=160,
        target_inventory_units=100,
        demand_index=0.7,
    )
    values.update(updates)
    return MarketEvent(**values)


def test_guardrail_prevents_destructive_price_match():
    decision = PricingEngine().decide(event())
    assert decision.published_price >= decision.floor_price
    assert decision.margin >= 0.1199
    assert decision.guardrail_applied


def test_high_demand_and_scarcity_raise_price():
    decision = PricingEngine().decide(
        event(cost=60, competitor_price=110, inventory_units=20, demand_index=1.6)
    )
    assert decision.published_price > decision.previous_price
    assert "elevated demand" in decision.reasons
    assert "scarce inventory" in decision.reasons
