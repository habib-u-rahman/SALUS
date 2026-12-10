"""Generic in-memory rate limiter for resend-code and forgot-password
cooldowns/hourly caps (Part E). Login brute-force protection is NOT here:
it is the per-account failed_login_count/locked_until columns on User
(see routes/auth.py login), because that needs to survive across worker
restarts and be visible to the admin, not just slow down one process.

In-memory is enough for a single-process academic demo; swap the module
-level dict for a Redis/DB-backed store if this ever runs multi-process.

Belongs to: Module 9 Login & Role-Based Access.
"""

import time
from collections import defaultdict

from app.core.errors import AppError

_hits: dict[str, list[float]] = defaultdict(list)


def _prune(key: str, window_seconds: float, now: float) -> list[float]:
    kept = [t for t in _hits[key] if now - t < window_seconds]
    _hits[key] = kept
    return kept


def seconds_since_last_hit(key: str, now: float | None = None) -> float | None:
    now = time.time() if now is None else now
    timestamps = _hits.get(key) or []
    if not timestamps:
        return None
    return now - max(timestamps)


def enforce_cooldown(
    key: str,
    cooldown_seconds: float,
    now: float | None = None,
    code: str = "rate_limited",
) -> None:
    """Raise AppError(code) if the last hit for `key` was less than
    `cooldown_seconds` ago (e.g. the 60s resend-code cooldown)."""
    now = time.time() if now is None else now
    elapsed = seconds_since_last_hit(key, now)
    if elapsed is not None and elapsed < cooldown_seconds:
        seconds_left = int(cooldown_seconds - elapsed) + 1
        raise AppError(
            code=code,
            message=f"Please wait {seconds_left} seconds before trying again.",
            status_code=429,
            extra={"seconds_left": seconds_left},
        )


def enforce_hourly_cap(
    key: str,
    max_per_hour: int,
    now: float | None = None,
    code: str = "rate_limited",
) -> None:
    """Raise AppError(code) if `key` already hit `max_per_hour` times in
    the last hour (e.g. 5 resend-code requests, 3 forgot-password
    requests)."""
    now = time.time() if now is None else now
    if len(_prune(key, 3600, now)) >= max_per_hour:
        raise AppError(
            code=code,
            message="Too many attempts. Please try again later.",
            status_code=429,
        )


def record_hit(key: str, now: float | None = None) -> None:
    _hits[key].append(time.time() if now is None else now)


def reset_all() -> None:
    """Test-only: clear all in-memory rate-limit state between tests."""
    _hits.clear()
