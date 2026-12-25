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
