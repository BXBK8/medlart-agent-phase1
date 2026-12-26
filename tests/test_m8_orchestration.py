import pytest
from pydantic import ValidationError

from medlart_agent_phase1.orchestration import ORCHESTRATION_PROMPT_TEMPLATE, AIOrchestrationResponse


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
    response = AIOrchestrationResponse(**invalid_data)
    assert response.intent == "making_up_intents"


def test_orchestration_response_missing_required_field():
    invalid_data = {
        "intent": "greeting",
        "requires_human": False,
    }
    with pytest.raises(ValidationError):
        AIOrchestrationResponse(**invalid_data)


def test_orchestration_prompt_contains_rules():
    assert "NEVER use Tunisian Derja" in ORCHESTRATION_PROMPT_TEMPLATE
    assert "NEVER diagnose" in ORCHESTRATION_PROMPT_TEMPLATE
    assert "valid JSON format only" in ORCHESTRATION_PROMPT_TEMPLATE
    assert "Consent status: {consent_status}" in ORCHESTRATION_PROMPT_TEMPLATE


def test_orchestration_prompt_accepts_commercial_facts():
    from medlart_agent_phase1.orchestration import ORCHESTRATION_PROMPT_TEMPLATE

    rendered = ORCHESTRATION_PROMPT_TEMPLATE.format(
        consent_status="granted",
        conversation_status="active",
        commercial_facts="APPROVED COMMERCIAL FACTS",
    )
    assert "APPROVED COMMERCIAL FACTS" in rendered
    assert "Consent status: granted" in rendered


def test_next_step_field_validated():
    from medlart_agent_phase1.orchestration import AIOrchestrationResponse

    valid = AIOrchestrationResponse(
        intent="greeting",
        response_text="Hello",
        requires_human=False,
        next_step="answer_question",
    )
    assert valid.next_step == "answer_question"

    invalid_data = {
        "intent": "greeting",
        "response_text": "Hello",
        "requires_human": False,
        "next_step": "invalid_step",
    }
    from pydantic import ValidationError

    with pytest.raises(ValidationError):
        AIOrchestrationResponse(**invalid_data)
