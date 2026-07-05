from pricing_poc.simulation import evaluate


def test_context_strategy_never_publishes_below_floor():
    metrics, rows = evaluate(count=356, seed=42)
    by_name = {metric.strategy: metric for metric in metrics}
    assert len(rows) == 356
    assert by_name["context_aware"].below_floor_count == 0
    assert by_name["rule_based"].below_floor_count > 0

