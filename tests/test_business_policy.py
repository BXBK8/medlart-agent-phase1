from medlart_agent_phase1.business.consent import get_consent_request_message, health_processing_allowed
from medlart_agent_phase1.business.escalation import (
    REASON_COMPLAINT,
    REASON_HUMAN_REQUEST,
    REASON_MINOR,
    REASON_URGENT_SYMPTOM,
    detect_escalation,
)
from medlart_agent_phase1.business.safety import medical_safety_guard
from medlart_agent_phase1.models import ConsentStatus


def test_consent_only_granted_allows_processing():
    assert health_processing_allowed(ConsentStatus.GRANTED) is True
    assert health_processing_allowed("granted") is True


def test_consent_blocks_non_granted_states():
    for status in (ConsentStatus.PENDING, ConsentStatus.DENIED, ConsentStatus.WITHDRAWN):
        assert health_processing_allowed(status) is False


def test_consent_request_message_present():
    assert isinstance(get_consent_request_message(), str)
    assert len(get_consent_request_message()) > 20


def test_escalation_detects_urgent_first():
    assert detect_escalation("I have severe chest pain and can't breathe") == REASON_URGENT_SYMPTOM


def test_escalation_detects_complaint():
    assert detect_escalation("I want to file a complaint and contact my lawyer") == REASON_COMPLAINT


def test_escalation_detects_human_request():
    assert detect_escalation("Can I talk to a human coordinator please") == REASON_HUMAN_REQUEST


def test_escalation_detects_minor():
    assert detect_escalation("I am 15 years old and interested") == REASON_MINOR


def test_escalation_none_for_benign():
    assert detect_escalation("Hello, what is the price for a consultation?") is None


def test_safety_guard_rejects_diagnosis():
    ok, reason = medical_safety_guard("I diagnose you with a condition")
    assert ok is False
    assert reason is not None


def test_safety_guard_rejects_guarantee():
    ok, _ = medical_safety_guard("The result is a guaranteed outcome")
    assert ok is False


def test_safety_guard_allows_benign():
    ok, reason = medical_safety_guard("I can help you schedule a consultation with a coordinator.")
    assert ok is True
    assert reason is None
