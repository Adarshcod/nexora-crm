import html

import httpx
from django.conf import settings


class EmailNotConfigured(RuntimeError):
    pass


def send_transactional_email(*, to, subject, heading, message, action_url="", action_label="Open Nexora"):
    if not settings.RESEND_API_KEY or not settings.TRANSACTIONAL_EMAIL_FROM:
        raise EmailNotConfigured("Transactional email is not configured")
    action = ""
    if action_url:
        action = f'<p><a href="{html.escape(action_url)}" style="display:inline-block;background:#5558e8;color:#fff;padding:12px 18px;border-radius:10px;text-decoration:none">{html.escape(action_label)}</a></p>'
    body = f"<div style='font-family:Arial,sans-serif;max-width:560px;margin:auto'><h1>{html.escape(heading)}</h1><p>{html.escape(message)}</p>{action}<p style='color:#64748b'>If you did not request this, no action is needed.</p></div>"
    response = httpx.post(
        "https://api.resend.com/emails",
        headers={"Authorization": f"Bearer {settings.RESEND_API_KEY}", "Content-Type": "application/json"},
        json={"from": settings.TRANSACTIONAL_EMAIL_FROM, "to": [to], "subject": subject, "html": body},
        timeout=20,
    )
    response.raise_for_status()
    return response.json()
