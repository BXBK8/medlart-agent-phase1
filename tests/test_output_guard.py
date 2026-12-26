from medlart_agent_phase1.business.output_guard import pricing_output_guard


def test_unverified_rejects_price_pattern():
    ok, reason = pricing_output_guard("The price is 3500 EUR for rhinoplasty.")
    assert ok is False
    assert "unverified" in (reason or "")


def test_unverified_rejects_percent():
    ok, reason = pricing_output_guard("We offer a 20% discount.")
    assert ok is False
    assert "unverified" in (reason or "")


def test_unverified_rejects_discount_word():
    ok, reason = pricing_output_guard("We have a special offer price.")
    assert ok is False
    assert "unverified" in (reason or "")


def test_unverified_allows_no_price_text():
    ok, reason = pricing_output_guard("Hello, how can I help you today?")
    assert ok is True
    assert reason is None


def test_verified_guard_allows_approved_price_and_rejects_unauthorized():
    import json
    import os
    import tempfile
    from pathlib import Path
    from unittest.mock import patch

    from medlart_agent_phase1.business.pricing import PricingEngine

    data = {
        "verified": True,
        "version": "1.0.0",
        "currency": "EUR",
        "procedures": [{"name": "Rhinoplastie", "price_eur": 2200, "pricing_model": "fixed", "inclusions": []}],
        "insurance": {"available": False, "countries": [], "tiers": []},
    }
    fd, path = tempfile.mkstemp(suffix=".json")
    os.close(fd)
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f)
        engine = PricingEngine(catalogue_path=Path(path))
        with patch("medlart_agent_phase1.business.output_guard.get_pricing_engine", return_value=engine):
            from medlart_agent_phase1.business.output_guard import pricing_output_guard

            ok, _reason = pricing_output_guard("The Rhinoplastie price is 2200 EUR.")
            assert ok is True
            ok2, reason2 = pricing_output_guard("The price is 9999 EUR.")
            assert ok2 is False
            assert "unauthorized_amount" in (reason2 or "")
    finally:
        os.remove(path)
