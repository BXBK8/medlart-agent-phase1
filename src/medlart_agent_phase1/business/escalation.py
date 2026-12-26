"""Deterministic escalation / handoff trigger detection.

Evaluated in application code (not by the model) so urgent, minor, complaint,
and explicit-human-request situations reliably pause automated replies.

NOTE: The authoritative minor-detection and urgent-symptom wording, and the
exact patient-facing escalation text, must be reviewed by MedlArt and a
qualified medical professional before LIVE activation. These keyword sets are
a conservative structural baseline only.
"""

from collections.abc import Sequence

REASON_URGENT_SYMPTOM = "urgent_symptom"
REASON_COMPLAINT = "complaint"
REASON_HUMAN_REQUEST = "human_request"
REASON_MINOR = "minor"

_URGENT_TERMS: tuple[str, ...] = (
    "chest pain",
    "difficulty breathing",
    "can't breathe",
    "severe bleeding",
    "unconscious",
    "stroke",
    "heart attack",
    "emergency",
    "life threatening",
    "douleur thoracique",
    "malaise grave",
    "urgence",
    "saignement abondant",
    "difficult? ? respirer",
)
_COMPLAINT_TERMS: tuple[str, ...] = (
    "complaint",
    "malpractice",
    "lawyer",
    "sue you",
    "terrible service",
    "r?clamation",
    "avocat",
    "mauvaise exp?rience",
)
_HUMAN_REQUEST_TERMS: tuple[str, ...] = (
    "talk to a human",
    "human coordinator",
    "real person",
    "speak to someone",
    "human please",
    "parler ? un humain",
    "responsable humain",
    "personne r?elle",
)
_MINOR_TERMS: tuple[str, ...] = (
    "i am a minor",
    "under 18",
    "mineur",
    "my son is a minor",
    "my daughter is a minor",
    "i am 17",
    "i am 16",
    "i am 15",
    "i am 14",
    "i am 13",
    "i am 12",
)


def _contains_any(text: str, terms: Sequence[str]) -> bool:
    return any(term in text for term in terms)


def detect_escalation(text: str) -> str | None:
    lowered = text.lower()
    if _contains_any(lowered, _URGENT_TERMS):
        return REASON_URGENT_SYMPTOM
    if _contains_any(lowered, _COMPLAINT_TERMS):
        return REASON_COMPLAINT
    if _contains_any(lowered, _HUMAN_REQUEST_TERMS):
        return REASON_HUMAN_REQUEST
    if _contains_any(lowered, _MINOR_TERMS):
        return REASON_MINOR
    return None
