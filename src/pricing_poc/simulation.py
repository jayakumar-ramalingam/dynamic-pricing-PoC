import argparse
import csv
import random
import statistics
from dataclasses import dataclass
from pathlib import Path

from .engine import PricingEngine
from .models import EventType, MarketEvent


@dataclass
class StrategyMetrics:
    strategy: str
    average_margin_pct: float
    margin_volatility_pct: float
    below_floor_count: int


def generate_events(count: int = 356, seed: int = 42) -> list[MarketEvent]:
    rng = random.Random(seed)
    events = []
    for i in range(count):
        cost = rng.uniform(30, 80)
        events.append(
            MarketEvent(
                event_type=rng.choice(list(EventType)),
                sku=f"SKU-{i % 12:03d}",
                cost=round(cost, 2),
                current_price=round(cost / rng.uniform(0.76, 0.90), 2),
                competitor_price=round(cost / rng.uniform(0.74, 0.94), 2),
                inventory_units=rng.randint(10, 190),
                demand_index=round(rng.uniform(0.55, 1.65), 3),
            )
        )
    return events


def _margin(price: float, cost: float) -> float:
    return (price - cost) / price


def evaluate(count: int = 356, seed: int = 42) -> tuple[list[StrategyMetrics], list[dict]]:
    engine = PricingEngine()
    events = generate_events(count, seed)
    margins = {"static": [], "rule_based": [], "context_aware": []}
    below_floor = {name: 0 for name in margins}
    rows: list[dict] = []

    for event in events:
        floor = event.cost / (1 - engine.policy.minimum_margin)
        static_price = event.current_price
        rule_price = min(event.current_price, event.competitor_price or event.current_price)
        decision = engine.decide(event)
        prices = {
            "static": static_price,
            "rule_based": rule_price,
            "context_aware": decision.published_price,
        }
        for name, price in prices.items():
            margins[name].append(_margin(price, event.cost))
            below_floor[name] += int(price + 1e-9 < floor)
        rows.append(
            {
                "event_id": str(event.event_id),
                "sku": event.sku,
                "cost": event.cost,
                "competitor_price": event.competitor_price,
                "static_price": round(static_price, 2),
                "rule_based_price": round(rule_price, 2),
                "context_price": decision.published_price,
                "context_margin_pct": round(decision.margin * 100, 2),
                "guardrail_applied": decision.guardrail_applied,
            }
        )

    metrics = [
        StrategyMetrics(
            strategy=name,
            average_margin_pct=round(statistics.mean(values) * 100, 2),
            margin_volatility_pct=round(statistics.pstdev(values) * 100, 2),
            below_floor_count=below_floor[name],
        )
        for name, values in margins.items()
    ]
    return metrics, rows


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the retail-pricing simulation")
    parser.add_argument("--events", type=int, default=356)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    metrics, rows = evaluate(args.events, args.seed)
    print("strategy        avg_margin%  volatility%  below_floor")
    for item in metrics:
        print(
            f"{item.strategy:<15} {item.average_margin_pct:>11.2f}  "
            f"{item.margin_volatility_pct:>11.2f}  {item.below_floor_count:>11}"
        )
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open("w", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=rows[0].keys())
            writer.writeheader()
            writer.writerows(rows)


if __name__ == "__main__":
    main()

