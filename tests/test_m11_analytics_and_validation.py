import json
import tempfile

import pytest
from fastapi.testclient import TestClient

from medlart_agent_phase1.analytics import record_anonymous_metric
from medlart_agent_phase1.config import Settings


def test_anonymous_metric_logging(caplog):
    import logging

    caplog.set_level(logging.INFO, logger="medlart.analytics")

    record_anonymous_metric("intent_pricing_inquiry", 1, "whatsapp")

    assert "ANALYTICS_METRIC: name=intent_pricing_inquiry" in caplog.text
    assert "value=1" in caplog.text
    assert "context=whatsapp" in caplog.text


def test_main_lifespan_valid_config():
    valid_data = {
        "version": "1.0.0",
        "pricing": {"version": "1.0.0", "is_verified": True, "procedures": []},
        "consent": {
            "version": "1.0.0",
            "request_message": "Test",
            "denied_message": "Test",
            "withdrawn_message": "Test",
        },
        "escalation": {
            "version": "1.0.0",
            "human_coordinator_contact": "test@test.com",
            "urgent_symptom_message": "Test",
            "minor_guardian_message": "Test",
        },
    }

    with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
        json.dump(valid_data, f)
        temp_path = f.name

    # Temporarily override settings for this test
    import medlart_agent_phase1.main as main_module

    original_settings = main_module.settings
    main_module.settings = Settings(config_file_path=temp_path)

    try:
        from medlart_agent_phase1.main import app

        with TestClient(app) as client:
            response = client.get("/api/v1/internal/health", headers={"X-Internal-Api-Key": "default_internal_key"})
            assert response.status_code == 200
    finally:
        main_module.settings = original_settings


def test_main_lifespan_invalid_config():
    invalid_data = {"version": "1.0.0"}  # Missing required fields

    with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
        json.dump(invalid_data, f)
        temp_path = f.name

    import medlart_agent_phase1.main as main_module

    original_settings = main_module.settings
    main_module.settings = Settings(config_file_path=temp_path)

    try:
        # Importing main should now raise RuntimeError during lifespan setup if we try to start it,
        # but since lifespan runs on startup, TestClient will catch the RuntimeError.
        from medlart_agent_phase1.main import app

        with pytest.raises(RuntimeError, match="Failed to load or validate business configuration"), TestClient(app) as client:
            pass
    finally:
        main_module.settings = original_settings
