from dataclasses import dataclass
from math import ceil
from time import perf_counter

from .models import MarketEvent, PricingDecision


@dataclass(frozen=True)
class PricingPolicy:
    minimum_margin: float = 0.12
    target_margin: float = 0.15
    max_price_change: float = 0.05
    demand_weight: float = 0.45
    inventory_weight: float = 0.30
    competitor_weight: float = 0.25


class PricingEngine:
    """Combines context signals, then enforces profitability before publication."""

    def __init__(self, policy: PricingPolicy | None = None) -> None:
        self.policy = policy or PricingPolicy()

    def decide(self, event: MarketEvent) -> PricingDecision:
        started = perf_counter()
        p = self.policy
        reasons: list[str] = []

        demand_signal = event.demand_index - 1.0
        inventory_ratio = event.inventory_units / event.target_inventory_units
        inventory_signal = max(-1.0, min(1.0, inventory_ratio - 1.0))

        competitor_signal = 0.0
        if event.competitor_price is not None:
            competitor_signal = max(
                -1.0,
                min(1.0, (event.competitor_price - event.current_price) / event.current_price),
            )

        context_score = (
            p.demand_weight * demand_signal
            - p.inventory_weight * inventory_signal
            + p.competitor_weight * competitor_signal
        )
        bounded_adjustment = max(-p.max_price_change, min(p.max_price_change, context_score * 0.08))
        proposed = event.current_price * (1.0 + bounded_adjustment)

        if demand_signal > 0.15:
            reasons.append("elevated demand")
        elif demand_signal < -0.15:
            reasons.append("soft demand")
        if inventory_signal > 0.20:
            reasons.append("excess inventory")
        elif inventory_signal < -0.20:
            reasons.append("scarce inventory")
        if competitor_signal < -0.02:
            reasons.append("competitor priced lower")
        elif competitor_signal > 0.02:
            reasons.append("competitor priced higher")

        # Margin is (price - cost) / price, so price >= cost / (1 - margin).
        floor = event.cost / (1.0 - p.minimum_margin)
        guardrail_applied = proposed < floor
        published = max(proposed, floor)
        if guardrail_applied:
            reasons.append("minimum-margin guardrail")
        if not reasons:
            reasons.append("context stable")

        # Currency publication must never round a guarded price below the floor.
        floor = ceil((floor - 1e-12) * 100) / 100
        published = ceil((published - 1e-12) * 100) / 100 if guardrail_applied else round(published, 2)
        margin = (published - event.cost) / published
        return PricingDecision(
            event_id=event.event_id,
            sku=event.sku,
            previous_price=event.current_price,
            proposed_price=round(proposed, 2),
            published_price=published,
            margin=round(margin, 4),
            floor_price=floor,
            guardrail_applied=guardrail_applied,
            context_score=round(context_score, 4),
            reasons=reasons,
            processing_ms=round((perf_counter() - started) * 1000, 4),
        )
