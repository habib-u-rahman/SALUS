"""Pydantic schemas for in-app notifications.

Belongs to: Module 7 Patient Portal.
"""

import uuid
from datetime import datetime

from pydantic import BaseModel


class NotificationOut(BaseModel):
    id: uuid.UUID
    kind: str
    title: str
    body: str
    data: dict
    read_at: datetime | None
    created_at: datetime

    model_config = {"from_attributes": True}
