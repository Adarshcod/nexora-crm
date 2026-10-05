from datetime import datetime

import httpx

from .crypto import decrypt_dict


class IntegrationError(RuntimeError):
    def __init__(self, message, *, status_code=502):
        super().__init__(message)
        self.status_code = status_code


def _values(connection):
    try:
        return connection.configuration or {}, decrypt_dict(connection.encrypted_secrets)
    except ValueError as exc:
        raise IntegrationError("Stored credentials cannot be decrypted.", status_code=409) from exc


def _required(values, *names):
    missing = [name for name in names if not str(values.get(name) or "").strip()]
    if missing:
        raise IntegrationError(f"Missing configuration: {', '.join(missing)}", status_code=409)


def _response(response):
    if response.is_error:
        raise IntegrationError(
            f"Provider rejected the request with HTTP {response.status_code}.",
            status_code=502,
        )
    if not response.content:
        return {}
    try:
        return response.json()
    except ValueError:
        return {"accepted": True}


def test_connection(connection):
    config, secrets = _values(connection)
    provider = connection.provider
    timeout = 20
    if provider == "website_leads":
        _required(config, "allowed_hosts")
        _required(secrets, "shared_secret")
        return {"connected": True, "detail": "Signing secret and allowed hosts are configured."}
    if provider == "resend":
        _required(secrets, "api_key")
        return _response(httpx.get("https://api.resend.com/domains", headers={"Authorization": f"Bearer {secrets['api_key']}"}, timeout=timeout))
    if provider in {"twilio_sms", "twilio_voice"}:
        _required(secrets, "account_sid", "auth_token")
        return _response(httpx.get(f"https://api.twilio.com/2010-04-01/Accounts/{secrets['account_sid']}.json", auth=(secrets["account_sid"], secrets["auth_token"]), timeout=timeout))
    if provider == "google_calendar":
        _required(secrets, "access_token")
        calendar_id = config.get("calendar_id") or "primary"
        return _response(httpx.get(f"https://www.googleapis.com/calendar/v3/calendars/{calendar_id}", headers={"Authorization": f"Bearer {secrets['access_token']}"}, timeout=timeout))
    if provider == "microsoft_calendar":
        _required(secrets, "access_token")
        calendar_id = config.get("calendar_id")
        path = f"/me/calendars/{calendar_id}" if calendar_id else "/me/calendar"
        return _response(httpx.get(f"https://graph.microsoft.com/v1.0{path}", headers={"Authorization": f"Bearer {secrets['access_token']}"}, timeout=timeout))
    raise IntegrationError("Unsupported integration provider.", status_code=400)


def execute(connection, payload):
    if not connection.is_enabled:
        raise IntegrationError("Integration is disabled.", status_code=409)
    config, secrets = _values(connection)
    provider = connection.provider
    timeout = 30
    if provider == "resend":
        _required(secrets, "api_key")
        _required(config, "from_email")
        _required(payload, "to", "subject", "html")
        return _response(httpx.post("https://api.resend.com/emails", headers={"Authorization": f"Bearer {secrets['api_key']}"}, json={"from": config["from_email"], "to": [payload["to"]], "subject": payload["subject"], "html": payload["html"]}, timeout=timeout))
    if provider in {"twilio_sms", "twilio_voice"}:
        _required(secrets, "account_sid", "auth_token")
        _required(config, "from_number")
        _required(payload, "to")
        base = f"https://api.twilio.com/2010-04-01/Accounts/{secrets['account_sid']}"
        if provider == "twilio_sms":
            _required(payload, "body")
            path = "/Messages.json"
            data = {"From": config["from_number"], "To": payload["to"], "Body": payload["body"]}
        else:
            _required(payload, "twiml")
            path = "/Calls.json"
            data = {"From": config["from_number"], "To": payload["to"], "Twiml": payload["twiml"]}
        return _response(httpx.post(base + path, data=data, auth=(secrets["account_sid"], secrets["auth_token"]), timeout=timeout))
    if provider in {"google_calendar", "microsoft_calendar"}:
        _required(secrets, "access_token")
        _required(payload, "title", "start", "end")
        for field in ("start", "end"):
            try:
                datetime.fromisoformat(str(payload[field]).replace("Z", "+00:00"))
            except ValueError as exc:
                raise IntegrationError(f"{field} must be an ISO-8601 datetime.", status_code=400) from exc
        headers = {"Authorization": f"Bearer {secrets['access_token']}", "Content-Type": "application/json"}
        attendees = [{"email": payload["attendee"]}] if payload.get("attendee") else []
        if provider == "google_calendar":
            calendar_id = config.get("calendar_id") or "primary"
            body = {"summary": payload["title"], "description": payload.get("description", ""), "start": {"dateTime": payload["start"]}, "end": {"dateTime": payload["end"]}, "attendees": attendees}
            url = f"https://www.googleapis.com/calendar/v3/calendars/{calendar_id}/events"
        else:
            calendar_id = config.get("calendar_id")
            path = f"/me/calendars/{calendar_id}/events" if calendar_id else "/me/events"
            body = {"subject": payload["title"], "body": {"contentType": "HTML", "content": payload.get("description", "")}, "start": {"dateTime": payload["start"], "timeZone": payload.get("time_zone", "UTC")}, "end": {"dateTime": payload["end"], "timeZone": payload.get("time_zone", "UTC")}, "attendees": [{"emailAddress": {"address": item["email"]}, "type": "required"} for item in attendees]}
            url = f"https://graph.microsoft.com/v1.0{path}"
        return _response(httpx.post(url, headers=headers, json=body, timeout=timeout))
    raise IntegrationError("This integration does not expose an action endpoint.", status_code=400)
