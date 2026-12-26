from medlart_agent_phase1.config_data.business_config import get_business_config
from medlart_agent_phase1.models import ConsentStatus


def get_consent_request_message() -> str:
    return get_business_config().consent.request_message


def health_processing_allowed(consent_status: ConsentStatus | str) -> bool:
    if isinstance(consent_status, str):
        consent_status = ConsentStatus(consent_status)
    return consent_status == ConsentStatus.GRANTED
