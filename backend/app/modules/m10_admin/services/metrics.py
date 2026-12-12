"""In-process counters behind the admin panel's "System health" card: how
fast readings are arriving, how many were rejected, and how long the risk
model takes to run. Kept in memory (they describe this running process,
not history - history lives in the observations/predictions tables).

Belongs to: Module 10 Admin Panel.
"""

import threading
import time
from collections import deque

_lock = threading.Lock()
_readings: deque[float] = deque(maxlen=20_000)
_rejections: deque[float] = deque(maxlen=5_000)
_runtimes_ms: deque[float] = deque(maxlen=500)
_started_at = time.time()


def record_readings(count: int) -> None:
    now = time.time()
    with _lock:
        _readings.extend([now] * count)


def record_rejections(count: int) -> None:
    now = time.time()
    with _lock:
        _rejections.extend([now] * count)


def record_model_runtime(ms: float) -> None:
    with _lock:
        _runtimes_ms.append(ms)


def snapshot() -> dict:
    now = time.time()
    with _lock:
        last_minute = sum(1 for t in _readings if now - t <= 60)
        last_hour = sum(1 for t in _readings if now - t <= 3600)
        rejected_hour = sum(1 for t in _rejections if now - t <= 3600)
        runtimes = list(_runtimes_ms)
    avg = sum(runtimes) / len(runtimes) if runtimes else None
    p95 = sorted(runtimes)[int(len(runtimes) * 0.95) - 1] if len(runtimes) >= 20 else None
    return {
        "readings_last_minute": last_minute,
        "readings_last_hour": last_hour,
        "rejected_last_hour": rejected_hour,
        "model_runtime_ms_avg": round(avg, 2) if avg is not None else None,
        "model_runtime_ms_p95": round(p95, 2) if p95 is not None else None,
        "uptime_seconds": int(now - _started_at),
    }
