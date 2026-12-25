import json
import tempfile

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from medlart_agent_phase1.analytics import record_anonymous_metric
from medlart_agent_phase1.config import Settings
from medlart_agent_phase1.models import Base, SystemState

TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"
test_engine = create_async_engine(TEST_DATABASE_URL, echo=False, connect_args={"check_same_thread": False}, poolclass=StaticPool)
TestSessionLocal = async_sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)


async def override_get_db():
    async with TestSessionLocal() as session:
        yield session


@pytest.fixture(autouse=True)
def setup_db_sync():
    import asyncio

    async def _setup():
        async with test_engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
            # Seed basic system state
            from sqlalchemy.orm import Session

            with Session(test_engine.sync_engine.connect()) as sync_session:
                sync_session.add(SystemState(id=1, runtime_mode="LIVE"))
                sync_session.commit()

    asyncio.run(_setup())
    yield

    async def _teardown():
        async with test_engine.begin() as conn:
            await conn.run_sync(Base.metadata.drop_all)

    asyncio.run(_teardown())


def test_anonymous_metric_logging(caplog):
    import logging

    caplog.set_level(logging.INFO, logger="medlart.analytics")

    record_anonymous_metric("intent_pricing_inquiry", 1, "whatsapp")

    assert "ANALYTICS_METRIC: name=intent_pricing_inquiry" in caplog.text
    assert "value=1" in caplog.text
    assert "context=whatsapp" in caplog.text


def test_main_lifespan_valid_config(setup_db_sync):
    valid_data = {
        "version": "1.0.0",
        "pricing": {"version": "1.0.0", "is_verified": True, "procedures": []},
        "consent": {
            "version": "1.0.0",
            "request_message": "Test",
            "denied_message": "Test",
            "withdrawn_message": "Test",
        },
        "escalation": {
            "version": "1.0.0",
            "human_coordinator_contact": "test@test.com",
            "urgent_symptom_message": "Test",
            "minor_guardian_message": "Test",
        },
    }

    with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
        json.dump(valid_data, f)
        temp_path = f.name

    import medlart_agent_phase1.main as main_module
    from medlart_agent_phase1.database import get_db

    original_settings = main_module.settings
    main_module.settings = Settings(config_file_path=temp_path)

    try:
        # Force re-import to pick up new settings and lifespan
        import importlib

        importlib.reload(main_module)
        from medlart_agent_phase1.main import app

        app.dependency_overrides[get_db] = override_get_db

        with TestClient(app) as client:
            response = client.get("/api/v1/internal/health", headers={"X-Internal-Api-Key": "default_internal_key"})
            assert response.status_code == 200
            data = response.json()
            assert data["runtime_mode"] == "LIVE"
    finally:
        main_module.settings = original_settings
        app.dependency_overrides.clear()


def test_main_lifespan_invalid_config():
    invalid_data = {"version": "1.0.0"}  # Missing required fields

    with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
        json.dump(invalid_data, f)
        temp_path = f.name

    import medlart_agent_phase1.main as main_module

    original_settings = main_module.settings
    main_module.settings = Settings(config_file_path=temp_path)

    try:
        import importlib

        importlib.reload(main_module)
        from medlart_agent_phase1.main import app

        with pytest.raises(RuntimeError, match="Failed to load or validate business configuration"), TestClient(app):
            pass
    finally:
        main_module.settings = original_settings
