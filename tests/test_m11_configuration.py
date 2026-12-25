import json
import tempfile

import pytest
from pydantic import ValidationError

from medlart_agent_phase1.config_data.business_config import (
    ConfigManager,
    get_business_config,
)


def test_config_manager_loads_valid_json():
    valid_data = {
        "version": "1.0.0",
        "pricing": {"version": "1.0.0", "is_verified": True, "procedures": []},
        "consent": {
            "version": "1.0.0",
            "request_message": "Test request",
            "denied_message": "Test denied",
            "withdrawn_message": "Test withdrawn",
        },
        "escalation": {
            "version": "1.0.0",
            "human_coordinator_contact": "test@test.com",
            "urgent_symptom_message": "Test urgent",
            "minor_guardian_message": "Test minor",
        },
    }

    with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
        json.dump(valid_data, f)
        temp_path = f.name

    manager = ConfigManager()
    manager._config = None  # Reset singleton state for test
    manager.load_from_file(temp_path)

    config = get_business_config()
    assert config.version == "1.0.0"
    assert config.consent.request_message == "Test request"


def test_config_manager_rejects_invalid_json():
    invalid_data = {
        "version": "1.0.0",
        # Missing pricing, consent, and escalation
    }

    with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
        json.dump(invalid_data, f)
        temp_path = f.name

    manager = ConfigManager()
    manager._config = None
    with pytest.raises(ValidationError):
        manager.load_from_file(temp_path)


def test_config_manager_fallback_default():
    manager = ConfigManager()
    manager._config = None
    config = get_business_config()
    assert config.version == "0.0.0"
    assert "consent" in config.consent.request_message.lower()
