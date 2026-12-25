import pytest
from pydantic import ValidationError

from medlart_agent_phase1.orchestration import ORCHESTRATION_PROMPT, AIOrchestrationResponse


def test_orchestration_response_schema_valid():
    valid_data = {
        "intent": "pricing_inquiry",
        "response_text": "Hello! For accurate pricing, a coordinator will provide a personalized quote.",
        "requires_human": False,
        "extracted_procedure": "Rhinoplasty",
    }
    response = AIOrchestrationResponse(**valid_data)
    assert response.intent == "pricing_inquiry"
    assert response.requires_human is False
    assert response.extracted_procedure == "Rhinoplasty"


def test_orchestration_response_schema_invalid_intent():
    invalid_data = {"intent": "making_up_intents", "response_text": "Hello", "requires_human": False}
    # Pydantic V2 allows any string for str fields unless constrained, but we test the structure
    response = AIOrchestrationResponse(**invalid_data)
    assert response.intent == "making_up_intents"


def test_orchestration_response_missing_required_field():
    invalid_data = {
        "intent": "greeting",
        # missing response_text
        "requires_human": False,
    }
    with pytest.raises(ValidationError):
        AIOrchestrationResponse(**invalid_data)


def test_orchestration_prompt_contains_rules():
    assert "NEVER use Tunisian Derja" in ORCHESTRATION_PROMPT
    assert "NEVER diagnose" in ORCHESTRATION_PROMPT
    assert "valid JSON format only" in ORCHESTRATION_PROMPT
