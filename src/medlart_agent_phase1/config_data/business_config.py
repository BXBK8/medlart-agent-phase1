import json
import logging
from pathlib import Path

from pydantic import BaseModel, Field, ValidationError

logger = logging.getLogger(__name__)


class ProcedurePrice(BaseModel):
    name: str
    price_eur: float
    description: str = ""
    is_verified: bool = False


class PricingCatalogue(BaseModel):
    version: str
    is_verified: bool = False
    procedures: list[ProcedurePrice] = Field(default_factory=list)


class ConsentConfig(BaseModel):
    version: str
    request_message: str
    denied_message: str
    withdrawn_message: str


class EscalationConfig(BaseModel):
    version: str
    human_coordinator_contact: str
    urgent_symptom_message: str
    minor_guardian_message: str
    safety_fallback_message: str = "For your safety and to provide accurate information, I recommend discussing this directly with one of our licensed medical coordinators. I can help you schedule a consultation."
    pricing_fallback_message: str = "For accurate and up-to-date pricing information, I recommend scheduling a consultation with one of our coordinators who can provide you with a personalized quote."
    human_handoff_message: str = "Thank you for your message. A human coordinator will contact you shortly."


class BusinessConfiguration(BaseModel):
    version: str
    pricing: PricingCatalogue
    consent: ConsentConfig
    escalation: EscalationConfig


class ConfigManager:
    _instance: ConfigManager | None = None
    _config: BusinessConfiguration | None = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def load_from_file(self, file_path: str | Path) -> None:
        try:
            with open(file_path, "r", encoding="utf-8-sig") as f:
                data = json.load(f)
            self._config = BusinessConfiguration(**data)
            logger.info(f"Successfully loaded business configuration version {self._config.version}")
        except (json.JSONDecodeError, ValidationError) as e:
            logger.error(f"Failed to load or validate business configuration: {e}")
            raise

    @property
    def config(self) -> BusinessConfiguration:
        if self._config is None:
            self._config = BusinessConfiguration(
                version="0.0.0",
                pricing=PricingCatalogue(version="0.0.0", is_verified=False),
                consent=ConsentConfig(
                    version="0.0.0",
                    request_message="Before we continue with any health-related discussion, we need your explicit consent to securely process your information. Please reply 'I consent' to proceed.",
                    denied_message="We respect your decision. We will not process your data.",
                    withdrawn_message="Your consent has been withdrawn. We will stop processing your data.",
                ),
                escalation=EscalationConfig(
                    version="0.0.0",
                    human_coordinator_contact="coordinator@medlart.tn",
                    urgent_symptom_message="This requires immediate medical attention. A human coordinator will contact you shortly.",
                    minor_guardian_message="As you are a minor, a parent or guardian must speak with our human coordinator.",
                ),
            )
        return self._config


def get_business_config() -> BusinessConfiguration:
    return ConfigManager().config
