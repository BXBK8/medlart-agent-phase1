import pytest
from medlart_agent_phase1.prompts import SYSTEM_PROMPT

def test_system_prompt_enforces_language_policy():
    assert "Tunisian Arabic" in SYSTEM_PROMPT or "Tunisian Derja" in SYSTEM_PROMPT
    assert "standard French" in SYSTEM_PROMPT or "Standard French" in SYSTEM_PROMPT
    assert "Modern Standard Arabic" in SYSTEM_PROMPT

def test_system_prompt_enforces_medical_safety():
    assert "diagnose" in SYSTEM_PROMPT.lower()
    assert "guarantee" in SYSTEM_PROMPT.lower() or "outcomes" in SYSTEM_PROMPT.lower()
    assert "medical professional" in SYSTEM_PROMPT.lower() or "human" in SYSTEM_PROMPT.lower()
