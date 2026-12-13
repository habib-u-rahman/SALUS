"""Sends verification codes and account-status emails via SMTP; in
development (no SMTP_HOST configured) it just logs the message to the
console instead, so the demo doesn't need a real mail server.

Belongs to: Module 9 Login & Role-Based Access.
"""

import logging
import re
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.utils import formataddr, formatdate, make_msgid
from pathlib import Path

from app.core.config import settings

logger = logging.getLogger(__name__)

_TAG_RE = re.compile(r"<[^>]+>")


def _text_fallback(html: str) -> str:
    """A plain-text alternative is good mail hygiene (and avoids the spam
    score penalty some providers give HTML-only mail) - strip tags rather
    than requiring every caller to hand-write one."""
    return re.sub(r"\n{3,}", "\n\n", _TAG_RE.sub("", html)).strip()

_TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "templates"


def _render(template_name: str, **context: str) -> str:
    body = (_TEMPLATES_DIR / template_name).read_text(encoding="utf-8")
    for key, value in context.items():
        body = body.replace(f"{{{{{key}}}}}", str(value))
    shell = (_TEMPLATES_DIR / "base.html").read_text(encoding="utf-8")
    return shell.replace("{{BODY}}", body)


def send_email(to_email: str, subject: str, html: str, text: str | None = None) -> None:
    """Send via SMTP using settings.SMTP_*; log to the console instead when
    settings.SMTP_HOST is empty (dev mode), so the demo works without a
    real mail server.

    Never raises: a registration or password-reset request already
    committed its DB changes before calling this, so a flaky SMTP
    connection must not turn into a 500 that strands the user mid-flow
    (they can always hit "resend code"). Failures are logged loudly
    instead, since they're otherwise invisible.
    """
    if not settings.SMTP_HOST:
        logger.info(
            "\n========== DEV EMAIL (no SMTP_HOST configured) ==========\n"
            "To: %s\nSubject: %s\n%s\n"
            "===========================================================",
            to_email,
            subject,
            text or html,
        )
        return

    message = MIMEMultipart("alternative")
    message["Subject"] = subject
    message["From"] = formataddr(("SALUS", settings.SMTP_FROM))
    message["To"] = to_email
    message["Date"] = formatdate(localtime=True)
    message["Message-ID"] = make_msgid(domain=settings.SMTP_FROM.rpartition("@")[2] or None)
    message.attach(MIMEText(text or _text_fallback(html), "plain"))
    message.attach(MIMEText(html, "html"))

    try:
        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=15) as server:
            server.starttls()
            if settings.SMTP_USER:
                server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            server.sendmail(settings.SMTP_FROM, [to_email], message.as_string())
    except Exception:
        logger.exception("Failed to send email to %s (subject=%r)", to_email, subject)
        return

    logger.info("Sent email to %s (subject=%r)", to_email, subject)


def send_verification_code_email(to_email: str, full_name: str, code: str) -> None:
    html = _render(
        "verify_code.html",
        FULL_NAME=full_name,
        CODE=code,
        MINUTES=settings.EMAIL_CODE_MINUTES,
    )
    send_email(to_email, "Your SALUS verification code", html, text=f"Your code: {code}")


def send_account_under_review_email(to_email: str, full_name: str, licence_label: str) -> None:
    html = _render("account_under_review.html", FULL_NAME=full_name, LICENCE_LABEL=licence_label)
    send_email(to_email, "Your SALUS account is under review", html)


def send_approved_email(to_email: str, full_name: str, role: str, ward_name: str | None) -> None:
    ward_suffix = f" ({ward_name})" if ward_name else ""
    html = _render("approved.html", FULL_NAME=full_name, ROLE=role.capitalize(), WARD_SUFFIX=ward_suffix)
    send_email(to_email, "Your SALUS account is approved", html)


def send_rejected_email(to_email: str, full_name: str, reason: str) -> None:
    html = _render("rejected.html", FULL_NAME=full_name, REASON=reason)
    send_email(to_email, "Your SALUS account request", html)


def send_needs_info_email(to_email: str, full_name: str, message: str) -> None:
    html = _render("needs_info.html", FULL_NAME=full_name, MESSAGE=message)
    send_email(to_email, "SALUS needs more information", html)


def send_reset_link_email(to_email: str, full_name: str, reset_url: str) -> None:
    html = _render(
        "reset_link.html",
        FULL_NAME=full_name,
        RESET_URL=reset_url,
        MINUTES=30,
    )
    send_email(to_email, "Reset your SALUS password", html)


def send_password_changed_email(to_email: str, full_name: str) -> None:
    html = _render("password_changed.html", FULL_NAME=full_name)
    send_email(to_email, "Your SALUS password was changed", html)
