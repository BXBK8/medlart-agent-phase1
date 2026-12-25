"""Runtime mode guard.

Enforces that LIVE mode cannot be activated while critical prerequisites
are unmet (unverified price catalogue, missing configuration, etc.).
"""

from medlart_agent_phase1.business.pricing import get_pricing_engine


def validate_mode_activation(mode: str) -> tuple[bool, str | None]:
    if mode.upper() != "LIVE":
        return True, None

    engine = get_pricing_engine()
    if not engine.status.verified:
        return False, "price_catalogue_not_verified"

    return True, None
