# core/failure_injector.py
# for testing - randomly fails operations to simulate real world failures
# useful to check if rollback and recovery works properly

import random
from core import audit_logger

_failure_mode = False
_rate = 0.4   # 40% chance of failure when mode is on


def set_failure_mode(enabled, rate=0.4):
    global _failure_mode, _rate
    _failure_mode = enabled
    _rate = rate
    status = "ON" if enabled else "OFF"
    audit_logger.log("Failure injection turned " + status + " rate=" + str(rate))
    print("Failure injection is now " + status + " (rate=" + str(int(rate*100)) + "%)")


def is_failure_mode():
    return _failure_mode


def should_fail(component=""):
    # randomly decide if this operation should fail
    if not _failure_mode:
        return False
    fail = random.random() < _rate
    if fail:
        audit_logger.log("INJECTED FAILURE in: " + component)
    return fail


def get_status():
    return "Failure mode: " + ("ON" if _failure_mode else "OFF") + " | Rate: " + str(int(_rate*100)) + "%"
