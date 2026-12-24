"""Grace period, cooldown, the "I AM SAFE" response and multi-layer verification."""
import time

GRACE_PERIOD = 10   # seconds the user has to press "I AM SAFE"
COOLDOWN = 120      # seconds before the same emergency can alert again (stops spam)
SAFE_WINDOW = 60    # seconds after "I AM SAFE" during which behaviour is double-checked

_state = {
    "pending": False,
    "start_time": None,
    "last_trigger": 0.0,
    "safe_at": 0.0,
}


def mark_safe():
    """Called when the user presses I AM SAFE: cancels any countdown."""
    _state["pending"] = False
    _state["start_time"] = None
    _state["safe_at"] = time.time()


def said_safe_recently():
    return time.time() - _state["safe_at"] < SAFE_WINDOW


def in_cooldown():
    return time.time() - _state["last_trigger"] < COOLDOWN


def record_trigger():
    _state["pending"] = False
    _state["start_time"] = None
    _state["last_trigger"] = time.time()


def check_grace_period(is_anomaly):
    """Returns SAFE, COOLDOWN, WAITING_<n>s or TRIGGER."""
    if not is_anomaly:
        _state["pending"] = False
        _state["start_time"] = None
        return "SAFE"

    if in_cooldown():
        return "COOLDOWN"

    if not _state["pending"]:
        _state["pending"] = True
        _state["start_time"] = time.time()
        return f"WAITING_{GRACE_PERIOD}s"

    elapsed = time.time() - _state["start_time"]
    if elapsed < GRACE_PERIOD:
        return f"WAITING_{int(GRACE_PERIOD - elapsed)}s"
    return "TRIGGER"


def verify_safety(said_safe, anomaly_count, high_risk, continuous_anomalies):
    """ANORA multi-layer verification. Returns (confirmed_danger, reason)."""
    # Layer 1: user said "safe" but anomalies keep coming (possible forced response)
    if said_safe and continuous_anomalies:
        return True, "Behavioural override: anomalies continued after 'I am safe'."

    # Layer 2: user said "safe" but they are in a high-risk context with repeated anomalies
    if said_safe and high_risk and anomaly_count >= 3:
        return True, "Environmental override: high-risk context after 'I am safe'."

    # Layer 3: no response at all during the grace period
    if not said_safe and anomaly_count >= 3:
        return True, "Confirmed anomaly: no safety response received."

    return False, ""
