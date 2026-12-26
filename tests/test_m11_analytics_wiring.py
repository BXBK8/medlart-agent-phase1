from unittest.mock import AsyncMock, patch

import pytest

from medlart_agent_phase1.analytics import record_anonymous_metric
from medlart_agent_phase1.config import Settings
from medlart_agent_phase1.context import ConversationContext
from medlart_agent_phase1.orchestration import orchestrate_response


def test_anonymous_metric_logging(caplog):
    import logging

    caplog.set_level(logging.INFO, logger="medlart.analytics")

    record_anonymous_metric("intent_pricing_inquiry", 1, "whatsapp")

    assert "ANALYTICS_METRIC: name=intent_pricing_inquiry" in caplog.text
    assert "value=1" in caplog.text
    assert "context=whatsapp" in caplog.text


@pytest.mark.asyncio
async def test_orchestration_records_failure_metric(caplog):
    import logging

    caplog.set_level(logging.INFO, logger="medlart.analytics")

    settings = Settings()

    context = ConversationContext(
        recent_messages=[],
        consent_status="granted",
        conversation_status="active",
    )

    with patch("medlart_agent_phase1.orchestration.get_ai_adapter") as mock_adapter:
        mock_adapter.return_value.generate_response = AsyncMock(return_value="invalid json")

        result = await orchestrate_response("test", context, settings)

        assert result.requires_human is True
        assert "orchestration_failed" in caplog.text


def test_analytics_function_signature():
    import inspect

    from medlart_agent_phase1.analytics import record_anonymous_metric

    sig = inspect.signature(record_anonymous_metric)
    params = list(sig.parameters.keys())
    assert "metric_name" in params
    assert "value" in params
    assert "context" in params
