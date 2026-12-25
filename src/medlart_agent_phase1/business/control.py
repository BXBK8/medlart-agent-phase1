"""Human control infrastructure: runtime mode, pause/resume, kill switch.

Provides durable mode storage (survives restarts) and admin operations.
Takeover is MANUAL-ONLY (admin endpoint); webhook auto-detection is deferred.
"""

from datetime import UTC, datetime

from sqlalchemy import select, update

from medlart_agent_phase1.models import SystemState

VALID_MODES = ("OFF", "SIMULATOR", "ALLOWLIST", "LIVE_SUPERVISED", "LIVE")


async def get_runtime_mode(db) -> str:
    result = await db.execute(select(SystemState).where(SystemState.id == 1))
    state = result.scalar_one_or_none()
    if not state:
        state = SystemState(id=1, runtime_mode="OFF")
        db.add(state)
        await db.flush()
    return str(state.runtime_mode)


async def set_runtime_mode(db, mode: str, updated_by: str = "admin") -> str:
    mode_upper = mode.upper()
    if mode_upper not in VALID_MODES:
        raise ValueError(f"Invalid mode: {mode}. Must be one of {VALID_MODES}")
    await db.execute(
        update(SystemState).where(SystemState.id == 1).values(runtime_mode=mode_upper, updated_at=datetime.now(UTC), updated_by=updated_by)
    )
    await db.flush()
    return mode_upper


async def is_processing_allowed(db, mode: str, conversation_status: str, allowlist: set | None = None) -> bool:
    if mode == "OFF":
        return False
    if conversation_status in ("paused", "handoff", "closed"):
        return False
    if mode == "SIMULATOR":
        return False  # Only synthetic traffic; real webhook traffic blocked
    if mode == "ALLOWLIST":
        return allowlist is not None  # Caller must check identity against allowlist
    return True
