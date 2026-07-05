# Event-Driven Margin-Preserving Pricing PoC

This runnable PoC implements the operational loop described in *An Event-Driven
Context-Aware Framework for Margin-Preserving Dynamic Pricing in High-Velocity
Retail Commerce Systems*.

It accepts market events asynchronously, combines demand, inventory, and
competitor context, limits each micro-adjustment, and applies a hard minimum
margin before publishing a price. A deterministic 356-event simulation compares
the context-aware strategy with static and single-trigger rule-based baselines.

## Architecture

```text
Retail event -> FastAPI ingestion -> asyncio event queue -> context evaluator
                                                     -> margin guardrail
                                                     -> latest price store
```

The in-memory queue and store keep the demonstration laptop-friendly. Their
interfaces are deliberate seams for Kafka/Redpanda and Redis in a production
version.

## Run

```bash
cd retail-pricing-poc
python -m venv .venv
source .venv/bin/activate
pip install -e '.[dev]'
pytest
pricing-simulate --events 356 --output output/simulation.csv
uvicorn pricing_poc.api:app --reload
```

Open `http://127.0.0.1:8000/docs` for the interactive API.

Example event:

```bash
curl -X POST http://127.0.0.1:8000/v1/events \
  -H 'content-type: application/json' \
  -d '{
    "event_type": "competitor_price",
    "sku": "SKU-001",
    "cost": 80,
    "current_price": 100,
    "competitor_price": 82,
    "inventory_units": 160,
    "target_inventory_units": 100,
    "demand_index": 0.7
  }'

curl http://127.0.0.1:8000/v1/prices/SKU-001
```

## Scope and interpretation

The PoC reproduces the paper's architecture and safety behavior, not its exact
reported percentages. The paper does not provide the original 356-event dataset,
complete source code, or calibrated pricing parameters. This project therefore
uses a seeded synthetic stream and reports its own reproducible metrics without
presenting them as a replication of the paper's experimental results.

