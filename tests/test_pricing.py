from pathlib import Path

from medlart_agent_phase1.business.pricing import PricingEngine, get_pricing_engine


def test_placeholder_catalogue_not_verified():
    engine = get_pricing_engine()
    assert engine.status.verified is False


def test_placeholder_catalogue_returns_error_on_lookup():
    engine = get_pricing_engine()
    result = engine.get_price("Rhinoplasty")
    assert result.is_success is False
    assert "not_verified" in (result.error or "")


def test_missing_catalogue_file():
    engine = PricingEngine(catalogue_path=Path("/nonexistent/path.json"))
    assert engine.status.verified is False


def test_corrupt_catalogue_file(tmp_path):
    bad_file = tmp_path / "bad.json"
    bad_file.write_text("not valid json {{{", encoding="utf-8")
    engine = PricingEngine(catalogue_path=bad_file)
    assert engine.status.verified is False


def test_verified_catalogue_with_procedure(tmp_path):
    good_file = tmp_path / "good.json"
    good_file.write_text(
        '{"verified": true, "version": "1.0", "procedures": [{"name": "Rhinoplasty", "price_eur": 3500, "inclusions": ["surgery", "anesthesia"]}]}',
        encoding="utf-8",
    )
    engine = PricingEngine(catalogue_path=good_file)
    assert engine.status.verified is True
    result = engine.get_price("Rhinoplasty")
    assert result.is_success is True
    assert result.price_eur == 3500


def test_verified_catalogue_procedure_not_found(tmp_path):
    good_file = tmp_path / "good.json"
    good_file.write_text('{"verified": true, "version": "1.0", "procedures": []}', encoding="utf-8")
    engine = PricingEngine(catalogue_path=good_file)
    result = engine.get_price("Unknown Procedure")
    assert result.is_success is False
    assert "procedure_not_found" in (result.error or "")
