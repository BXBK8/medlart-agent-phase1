from medlart_agent_phase1.business.mode_guard import validate_mode_activation


def test_off_mode_always_allowed():
    ok, reason = validate_mode_activation("OFF")
    assert ok is True
    assert reason is None


def test_simulator_mode_allowed():
    ok, reason = validate_mode_activation("SIMULATOR")
    assert ok is True
    assert reason is None


def test_live_mode_blocked_when_unverified():
    ok, reason = validate_mode_activation("LIVE")
    assert ok is False
    assert "not_verified" in (reason or "")
