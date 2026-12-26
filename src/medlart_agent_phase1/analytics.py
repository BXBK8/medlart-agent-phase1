import logging
from datetime import UTC, datetime

logger = logging.getLogger("medlart.analytics")


def record_anonymous_metric(metric_name: str, value: int = 1, context: str = "") -> None:
    """
    Records an anonymous, privacy-preserving metric.
    CRITICAL: DO NOT log any PII, message content, or user identifiers here.
    Only categorical data (e.g., intent names, guardrail trigger counts) is allowed.
    """
    logger.info(f"ANALYTICS_METRIC: name={metric_name}, value={value}, context={context}, timestamp={datetime.now(UTC).isoformat()}")
