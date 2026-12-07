"""Sends verification codes and password-reset emails via SMTP; in
development (no SMTP_HOST configured) it just logs the message to the
console instead, so the demo doesn't need a real mail server.

Belongs to: Module 9 Login & Role-Based Access.
"""


def send_email_code(to_email: str, code: str, purpose: str) -> None:
    """TODO: send via SMTP using settings.SMTP_*; print(code) when
    settings.SMTP_HOST is empty (dev mode)."""
