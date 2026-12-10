"""Writes entries to the audit log. Never put passwords, codes, or raw
tokens in `details` - only hashes, booleans, counts, and other
non-secret context an admin reviewing the log should see.

Belongs to: Module 10 Admin Panel.
"""

import uuid

from sqlalchemy.orm import Session

from app.modules.m10_admin.models.audit_log import ActorType, AuditLog


def log_action(
    db: Session,
    *,
    action: str,
    actor_user_id: uuid.UUID | None = None,
    actor_type: ActorType = ActorType.USER,
    entity: str | None = None,
    entity_id: str | None = None,
    details: dict | None = None,
    ip_address: str | None = None,
) -> AuditLog:
    entry = AuditLog(
        actor_user_id=actor_user_id,
        actor_type=actor_type,
        action=action,
        entity=entity,
        entity_id=str(entity_id) if entity_id is not None else None,
        details=details or {},
        ip_address=ip_address,
    )
    db.add(entry)
    db.flush()
    return entry
