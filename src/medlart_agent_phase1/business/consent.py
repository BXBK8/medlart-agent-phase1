"""Deterministic consent enforcement for the MedlArt AI Sales Agent.

Enforces the boundary between minimally persisting an inbound event (always
allowed) and processing its contents as health data or sending it to an AI
provider (requires explicit consent).
"""

from medlart_agent_phase1.models import ConsentStatus

CONSENT_REQUEST_MESSAGE = (
    "Before we continue with any health-related discussion, we need your explicit consent to securely "
    "process your information. Please reply 'I consent' to proceed, or 'No' to decline. Your privacy and "
    "safety are our priority."
)


def health_processing_allowed(consent_status: ConsentStatus | str) -> bool:
    if isinstance(consent_status, str):
        consent_status = ConsentStatus(consent_status)
    return consent_status == ConsentStatus.GRANTED
