"""A tiny in-process publish/subscribe hub so Module 1 can hand off work
("a panel of readings was just saved") without importing Module 2 or
Module 8 - they subscribe to the event name instead. Handlers run after
the triggering database commit (call publish() right after db.commit(),
never before - a handler must only ever see committed data) and a
handler's own failure is logged and swallowed, never allowed to break the
save that triggered it.

Belongs to: shared infrastructure (app/core), used by every module.
"""

import logging
from collections import defaultdict
from collections.abc import Callable

logger = logging.getLogger("app.events")

Handler = Callable[[dict], None]

_subscribers: dict[str, list[Handler]] = defaultdict(list)


def subscribe(event: str, handler: Handler) -> None:
    _subscribers[event].append(handler)


def publish(event: str, payload: dict) -> None:
    """Call every handler subscribed to `event`. Each handler's exceptions
    are caught and logged individually, so one broken subscriber can never
    stop another from running or break the caller's own request."""
    for handler in _subscribers.get(event, []):
        try:
            handler(payload)
        except Exception:  # noqa: BLE001 - a subscriber's bug must never break intake
            logger.exception("event handler failed for %s", event)


def reset_all() -> None:
    """Test-only: clear every subscription between tests."""
    _subscribers.clear()


# --- Example subscriptions for other modules to register at import time
# (e.g. from their own app/modules/<name>/__init__.py or a startup hook).
# Commented out here because Module 2 and Module 8 don't exist yet - this
# is only documentation of the intended hand-off shape.
#
# from app.modules.m02_sepsis_prediction.services.scoring import score_risk
# events.subscribe("observations.recorded", lambda payload: score_risk(payload["patient_id"]))
#
# from app.modules.m08_dashboard.websocket.manager import push_new_readings
# events.subscribe("observations.recorded", lambda payload: push_new_readings(**payload))
