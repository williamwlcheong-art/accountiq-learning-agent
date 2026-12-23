from pathlib import Path
import sys


BACKEND_DIR = Path(__file__).resolve().parents[1] / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from report_email import _report_link


def test_report_link_uses_next_proxy_for_frontend_origin():
    assert (
        _report_link("http://localhost:3000", 42)
        == "http://localhost:3000/api/backend/wizard/report/42/view"
    )


def test_report_link_uses_direct_viewer_for_fastapi_origin():
    assert (
        _report_link("http://localhost:8765", 42)
        == "http://localhost:8765/wizard/report/42/view"
    )


def test_password_reset_email_is_explicit_and_uses_safe_transport_configuration(monkeypatch):
    import asyncio

    import report_email

    monkeypatch.setenv("SMTP_HOST", "smtp.example.invalid")
    monkeypatch.setenv("SMTP_USER", "accountiq@example.invalid")
    monkeypatch.setenv("SMTP_PASSWORD", "test-only-smtp-password")
    monkeypatch.setenv("APP_BASE_URL", "https://accountiq.example")
    assert report_email.password_reset_email_available() is True

    monkeypatch.setenv("APP_BASE_URL", "http://accountiq.example")
    assert report_email.password_reset_email_available() is False
    monkeypatch.setenv("APP_BASE_URL", "https://accountiq.example/path")
    assert report_email.password_reset_email_available() is False


def test_password_reset_email_body_carries_one_use_link_without_real_smtp(monkeypatch):
    import asyncio
    from email import message_from_string

    import report_email

    monkeypatch.setenv("SMTP_HOST", "smtp.example.invalid")
    monkeypatch.setenv("SMTP_USER", "accountiq@example.invalid")
    monkeypatch.setenv("SMTP_PASSWORD", "test-only-smtp-password")
    captured: list[str] = []
    monkeypatch.setattr(report_email, "_send_smtp_blocking", lambda *args: captured.append(args[-1]))

    token = "synthetic-reset-token-12345678901234567890"
    sent = asyncio.run(report_email.send_password_reset_email(
        "owner@example.invalid",
        f"https://accountiq.example/reset-password#token={token}",
    ))

    assert sent is True
    assert len(captured) == 1
    message = message_from_string(captured[0])
    assert message["Subject"] == "Reset your AccountIQ password"
    body = "\n".join(
        part.get_payload(decode=True).decode("utf-8")
        for part in message.walk()
        if part.get_content_maintype() == "text"
    )
    assert "one hour" in body
    assert token in body
