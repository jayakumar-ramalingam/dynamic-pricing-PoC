"""Margin-preserving dynamic-pricing proof of concept."""

from .engine import PricingEngine
from .models import MarketEvent, PricingDecision

__all__ = ["MarketEvent", "PricingDecision", "PricingEngine"]

