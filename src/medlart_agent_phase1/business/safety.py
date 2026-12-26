"""Deterministic medical-safety output guard.

Code-level enforcement that complements (and does not rely on) the prompt-level
rules in prompts.py. Inspects the model's PROPOSED response and rejects it when
it contains disallowed medical claims (diagnosis, outcome guarantees, or claims
of interpreting images/documents).

NOTE: The authoritative clinical lexicon must be reviewed by a qualified medical
professional before LIVE activation. These patterns are a conservative,
high-precision structural baseline; commercial/price validation is handled by
the pricing engine (M3b).
"""

_DISALLOWED_CLAIMS: tuple[str, ...] = (
    "i diagnose",
    "you are diagnosed",
    "you suffer from",
    "you have cancer",
    "guaranteed result",
    "guaranteed outcome",
    "100% success",
    "no risks",
    "i can interpret",
    "i can read your",
    "from your photo i",
    "from your image i",
    "based on your x-ray",
    "based on your scan",
)


def medical_safety_guard(response_text: str) -> tuple[bool, str | None]:
    lowered = response_text.lower()
    for claim in _DISALLOWED_CLAIMS:
        if claim in lowered:
            return False, f"disallowed_medical_claim:{claim}"
    return True, None
