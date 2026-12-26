"""Deterministic pricing engine.

Loads the versioned price catalogue and provides approved commercial facts
to the application. The AI model NEVER selects or invents prices; it receives
only the approved values injected by this engine.

While the catalogue has verified=false, all lookups return an explicit
not_verified error, the facts block is empty, and the LIVE-mode guard blocks
production activation.
"""

import json
from dataclasses import dataclass
from pathlib import Path


@dataclass
class PriceResult:
    procedure_name: str | None = None
    price_eur: float | None = None
    inclusions: list[str] | None = None
    error: str | None = None

    @property
    def is_success(self) -> bool:
        return self.error is None


@dataclass
class CatalogueStatus:
    verified: bool
    version: str
    procedure_count: int


class PricingEngine:
    def __init__(self, catalogue_path: Path | None = None):
        if catalogue_path is None:
            catalogue_path = Path(__file__).parent.parent / "data" / "price_catalogue.json"
        self._catalogue_path = catalogue_path
        self._catalogue: dict = {}
        self._load()

    def _load(self) -> None:
        if not self._catalogue_path.exists():
            self._catalogue = {"verified": False, "version": "missing", "procedures": [], "insurance": {}}
            return
        try:
            self._catalogue = json.loads(self._catalogue_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError, OSError:
            self._catalogue = {"verified": False, "version": "corrupt", "procedures": [], "insurance": {}}

    @property
    def status(self) -> CatalogueStatus:
        procedures = self._catalogue.get("procedures", [])
        return CatalogueStatus(
            verified=self._catalogue.get("verified", False),
            version=self._catalogue.get("version", "unknown"),
            procedure_count=len(procedures),
        )

    def get_price(self, procedure_name: str) -> PriceResult:
        status = self.status
        if not status.verified:
            return PriceResult(error="price_catalogue_not_verified")

        normalized = procedure_name.strip().lower()
        for procedure in self._catalogue.get("procedures", []):
            if procedure.get("name", "").strip().lower() == normalized:
                return PriceResult(
                    procedure_name=procedure.get("name"),
                    price_eur=procedure.get("price_eur"),
                    inclusions=procedure.get("inclusions", []),
                )

        return PriceResult(error=f"procedure_not_found:{procedure_name}")

    def get_all_procedure_names(self) -> list[str]:
        if not self.status.verified:
            return []
        return [p.get("name", "") for p in self._catalogue.get("procedures", [])]

    def is_quote_on_request(self, procedure_name: str) -> bool:
        if not self.status.verified:
            return False
        normalized = procedure_name.strip().lower()
        for procedure in self._catalogue.get("procedures", []):
            if procedure.get("name", "").strip().lower() == normalized:
                return str(procedure.get("pricing_model", "")) == "quote_on_request"
        return False

    def get_insurance_facts(self) -> str:
        if not self.status.verified:
            return ""
        ins = self._catalogue.get("insurance", {})
        if not ins.get("available", False):
            return ""
        parts: list[str] = []
        countries = ins.get("countries", [])
        if countries:
            parts.append("Available in: " + ", ".join(countries) + ".")
        for tier in ins.get("tiers", []):
            name = tier.get("name", "")
            premium = tier.get("premium_eur")
            clinic = tier.get("private_clinic_services_eur")
            travel = tier.get("hotel_flight_eur")
            duration = tier.get("duration")
            if premium is None:
                continue
            seg = f"{name}: one-time premium {premium} EUR"
            if clinic is not None:
                seg += f", private-clinic services up to {clinic} EUR"
            if travel is not None:
                seg += f", hotel and flight up to {travel} EUR"
            if duration is not None:
                seg += f", duration {duration}"
            parts.append(seg + ".")
        if not parts:
            return ""
        return "Complication insurance (verify eligibility with a coordinator; never promise coverage): " + " ".join(parts)

    def build_commercial_facts_block(self) -> str:
        if not self.status.verified:
            return ""
        lines = [
            "APPROVED COMMERCIAL FACTS (authoritative; use ONLY these values):",
        ]
        for name in self.get_all_procedure_names():
            if self.is_quote_on_request(name):
                lines.append(f"- {name}: quote on request (no fixed price)")
                continue
            result = self.get_price(name)
            if result.is_success and result.price_eur is not None:
                lines.append(f"- {name}: {result.price_eur} EUR (surgery only)")
        insurance = self.get_insurance_facts()
        if insurance:
            lines.append(insurance)
        lines.append(
            "When the patient asks the price of ONE procedure from this list, you may state its exact EUR "
            "amount and must note it is surgery-only. Never combine procedures, invent totals, discounts or percentages."
        )
        return chr(10).join(lines)


_engine: PricingEngine | None = None


def get_pricing_engine() -> PricingEngine:
    global _engine
    if _engine is None:
        _engine = PricingEngine()
    return _engine
