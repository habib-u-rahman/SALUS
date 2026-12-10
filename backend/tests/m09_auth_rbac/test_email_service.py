"""Direct unit tests for the email service itself (template rendering and
the dev-console / real-SMTP branches) - the route-level tests in
test_auth.py monkeypatch around this module entirely, so it needs its
own coverage.

Belongs to: Module 9 Login & Role-Based Access.
"""

from unittest.mock import MagicMock, patch

from app.modules.m09_auth_rbac.services import email


def test_dev_mode_logs_instead_of_sending(caplog):
    with patch.object(email.settings, "SMTP_HOST", ""):
        with caplog.at_level("INFO"):
            email.send_email("someone@example.com", "Subject", "<p>hi</p>", text="hi")
    assert "DEV EMAIL" in caplog.text
    assert "someone@example.com" in caplog.text


def test_smtp_mode_sends_via_smtplib():
    fake_server = MagicMock()
    fake_smtp = MagicMock()
    fake_smtp.__enter__ = MagicMock(return_value=fake_server)
    fake_smtp.__exit__ = MagicMock(return_value=False)

    with (
        patch.object(email.settings, "SMTP_HOST", "smtp.example.com"),
        patch.object(email.settings, "SMTP_USER", "user"),
        patch.object(email.settings, "SMTP_PASSWORD", "pw"),
        patch("smtplib.SMTP", return_value=fake_smtp) as smtp_ctor,
    ):
        email.send_email("someone@example.com", "Subject", "<p>hi</p>", text="hi")

    smtp_ctor.assert_called_once()
    fake_server.starttls.assert_called_once()
    fake_server.login.assert_called_once_with("user", "pw")
    fake_server.sendmail.assert_called_once()


def test_send_verification_code_email_renders_code():
    with patch.object(email, "send_email") as mock_send:
        email.send_verification_code_email("p@example.com", "Pat", "123456")
    args, _ = mock_send.call_args
    assert "123456" in args[2]


def test_send_account_under_review_email_renders_licence_label():
    with patch.object(email, "send_email") as mock_send:
        email.send_account_under_review_email("d@example.com", "Dr. X", "PMDC registration number")
    args, _ = mock_send.call_args
    assert "PMDC registration number" in args[2]


def test_send_approved_email_with_and_without_ward():
    with patch.object(email, "send_email") as mock_send:
        email.send_approved_email("d@example.com", "Dr. X", "doctor", "Ward B - Medicine")
    assert "Ward B - Medicine" in mock_send.call_args[0][2]

    with patch.object(email, "send_email") as mock_send:
        email.send_approved_email("d@example.com", "Dr. X", "doctor", None)
    assert mock_send.call_args[0][2]


def test_send_rejected_email_renders_reason():
    with patch.object(email, "send_email") as mock_send:
        email.send_rejected_email("d@example.com", "Dr. X", "Licence could not be confirmed.")
    assert "Licence could not be confirmed." in mock_send.call_args[0][2]


def test_send_needs_info_email_renders_message():
    with patch.object(email, "send_email") as mock_send:
        email.send_needs_info_email("d@example.com", "Dr. X", "Please re-upload your licence.")
    assert "Please re-upload your licence." in mock_send.call_args[0][2]


def test_send_reset_link_email_renders_url():
    with patch.object(email, "send_email") as mock_send:
        email.send_reset_link_email("p@example.com", "Pat", "https://salus.local/reset?token=abc")
    assert "https://salus.local/reset?token=abc" in mock_send.call_args[0][2]


def test_send_password_changed_email():
    with patch.object(email, "send_email") as mock_send:
        email.send_password_changed_email("p@example.com", "Pat")
    assert mock_send.call_args[0][2]
