"""List pending doctor/nurse account requests and approve/reject them.

Belongs to: Module 10 Admin Panel.
"""

from fastapi import APIRouter

router = APIRouter(prefix="/admin/account-requests", tags=["admin-account-requests"])
