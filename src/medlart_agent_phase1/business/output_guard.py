"""Deterministic output guard for pricing and commercial claims.

Validates AI-generated responses against the approved price catalogue.
Rejects unauthorized amounts, combined totals, discounts, and percentages.

While the catalogue is unverified, any price-like pattern is rejected to
prevent the model from inventing commercial facts.
"""

import re

from medlart_agent_phase1.business.pricing import get_pricing_engine

_PRICE_PATTERN = re.compile(r"\b(\d+[.,]?\d*)\s*(?:eur|euros?|dinars?|tnd|usd|\$)\b", re.IGNORECASE)
_PERCENT_PATTERN = re.compile(r"\b\d+[.,]?\d*\s*%\b")
_DISCOUNT_PATTERN = re.compile(r"\b(discount|reduction|promo|offer price|special price)\b", re.IGNORECASE)
_COMBINED_TOTAL_PATTERN = re.compile(r"\b(total|combined|package|bundle|sum)\b", re.IGNORECASE)


def pricing_output_guard(response_text: str) -> tuple[bool, str | None]:
    engine = get_pricing_engine()
    status = engine.status

    if not status.verified:
        if _PRICE_PATTERN.search(response_text):
            return False, "price_mentioned_while_catalogue_unverified"
        if _PERCENT_PATTERN.search(response_text):
            return False, "percentage_mentioned_while_catalogue_unverified"
        if _DISCOUNT_PATTERN.search(response_text):
            return False, "discount_mentioned_while_catalogue_unverified"
        return True, None

    approved_prices: set[str] = set()
    for name in engine.get_all_procedure_names():
        result = engine.get_price(name)
        if result.is_success and result.price_eur is not None:
            approved_prices.add(str(result.price_eur))
            approved_prices.add(f"{result.price_eur:.2f}")
            approved_prices.add(f"{result.price_eur:.0f}")

    for match in _PRICE_PATTERN.finditer(response_text):
        amount = match.group(1)
        if amount not in approved_prices:
            return False, f"unauthorized_amount:{amount}"

    if _PERCENT_PATTERN.search(response_text):
        return False, "percentage_in_response"
    if _DISCOUNT_PATTERN.search(response_text):
        return False, "discount_in_response"
    if _COMBINED_TOTAL_PATTERN.search(response_text):
        return False, "combined_total_in_response"

    return True, None
