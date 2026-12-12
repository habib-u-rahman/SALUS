"""Connection manager for dashboard WebSocket clients.

Each connection remembers who it belongs to (user id, role, ward, and the
patients they may see - see access.visible_patient_ids), so an event is
only delivered to people allowed to see that patient:

- admin:  every event (live activity view)
- doctor: patients in their ward, their attending patients, and anyone
  explicitly assigned to them (matches access.visible_patients_query)
- nurse:  patients assigned to them (same rule as doctor)
- patient: their own record only

Events are produced inside synchronous request handlers and background
threads, so `publish()` is thread-safe: it hands the message to the event
loop that owns the sockets.

Belongs to: Module 8 Doctor & Nurse Dashboard.
"""

import asyncio
import json
import logging
import uuid
from dataclasses import dataclass, field

from fastapi import WebSocket

logger = logging.getLogger(__name__)


@dataclass(eq=False)
class Client:
    websocket: WebSocket
    user_id: uuid.UUID
    role: str
    ward_id: uuid.UUID | None = None
    patient_ids: set[uuid.UUID] = field(default_factory=set)


class ConnectionManager:
    def __init__(self) -> None:
        self._clients: set[Client] = set()
        self._loop: asyncio.AbstractEventLoop | None = None

    def bind_loop(self, loop: asyncio.AbstractEventLoop) -> None:
        self._loop = loop

    @property
    def connection_count(self) -> int:
        return len(self._clients)

    def connected_users(self) -> set[uuid.UUID]:
        return {c.user_id for c in self._clients}

    async def connect(self, client: Client) -> None:
        self._clients.add(client)
        if self._loop is None:
            self._loop = asyncio.get_running_loop()

    async def disconnect(self, client: Client) -> None:
        self._clients.discard(client)

    def refresh_scope(self, user_id: uuid.UUID, patient_ids: set[uuid.UUID]) -> None:
        """Update which patients a connected nurse/patient may hear about
        (called after assignments change)."""
        for c in self._clients:
            if c.user_id == user_id:
                c.patient_ids = set(patient_ids)

    @staticmethod
    def _allowed(client: Client, ward_id: uuid.UUID | None, patient_id: uuid.UUID | None) -> bool:
        if client.role == "admin":
            return True
        if patient_id is None:
            return False
        if client.role == "doctor" and ward_id is not None and ward_id == client.ward_id:
            return True
        return patient_id in client.patient_ids  # doctor (outside ward), nurse, patient

    async def broadcast(
        self, message: dict, ward_id: uuid.UUID | None = None, patient_id: uuid.UUID | None = None
    ) -> None:
        text = json.dumps(message, default=str)
        dead: list[Client] = []
        for client in list(self._clients):
            if not self._allowed(client, ward_id, patient_id):
                continue
            try:
                await client.websocket.send_text(text)
            except Exception:  # client went away mid-send
                dead.append(client)
        for client in dead:
            self._clients.discard(client)

    def publish(
        self, message: dict, ward_id: uuid.UUID | None = None, patient_id: uuid.UUID | None = None
    ) -> None:
        """Thread-safe fire-and-forget broadcast, usable from sync code."""
        loop = self._loop
        if loop is None or loop.is_closed() or not self._clients:
            return
        coro = self.broadcast(message, ward_id=ward_id, patient_id=patient_id)
        try:
            running = asyncio.get_running_loop()
        except RuntimeError:
            running = None
        if running is loop:
            loop.create_task(coro)
        else:
            asyncio.run_coroutine_threadsafe(coro, loop)


manager = ConnectionManager()
